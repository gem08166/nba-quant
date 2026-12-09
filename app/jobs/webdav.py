"""WebDAV 最小客户端（httpx），默认对接自有 VPS 上的 nginx dav-ext。

只用到 PUT / GET / MKCOL / PROPFIND / MOVE / DELETE 六个动作，够台账同步用。
这层只能跑在服务端（本机 API/watch 与 VPS 哨兵），浏览器直连有 CORS/证书问题。

路径约定（相对 NBAQ_WEBDAV_URL，本机默认 https://43.162.117.228:9443/nbaq-dav/）：
    nbaq/bets.json        合并后的全量台账（PC 每轮推送，手机可导入）
    nbaq/inbox/*.json     手机导出的台账片段，PC 拉取合并后移入 done/
"""
from __future__ import annotations

import re
import time

import httpx

from ..config import (
    WEBDAV_CA,
    WEBDAV_PASS,
    WEBDAV_URL,
    WEBDAV_USER,
    WEBDAV_VERIFY,
)

FOLDER = "nbaq"
LEDGER = f"{FOLDER}/bets.json"
INBOX = f"{FOLDER}/inbox"
DONE = f"{INBOX}/done"
STATIC = f"{FOLDER}/static.json"
LIVE = f"{FOLDER}/live.json"
# 删除墓碑：跨设备同步「哪些注单被用户删掉了」，否则云端台账会把它们合并回来
DELETED = f"{FOLDER}/deleted.json"
SNAP_INBOX = f"{FOLDER}/snapshots/inbox"
SNAP_DONE = f"{SNAP_INBOX}/done"
# 夜间哨兵（VPS）导出的干净源数据：nbaq/sentinel/<slate>.json
SENTINEL = f"{FOLDER}/sentinel"


def enabled() -> bool:
    """三项齐全才算启用：URL 缺失时不应去拼相对路径（会报 missing protocol）。"""
    return bool(WEBDAV_URL and WEBDAV_USER and WEBDAV_PASS)


def _client() -> httpx.Client:
    # 自有 VPS 用自签证书：优先用 NBAQ_WEBDAV_CA 指定的证书做信任锚，
    # 否则按 NBAQ_WEBDAV_VERIFY 决定是否校验（默认校验）。
    verify: bool | str = WEBDAV_CA or WEBDAV_VERIFY
    return httpx.Client(
        auth=(WEBDAV_USER, WEBDAV_PASS),
        headers={"User-Agent": "nba-quant-sync/0.1"},
        timeout=30.0,
        follow_redirects=True,
        verify=verify,
    )


def _url(path: str) -> str:
    base = WEBDAV_URL if WEBDAV_URL.endswith("/") else WEBDAV_URL + "/"
    return base + path


def _retry(fn, attempts: int = 3, base_delay: float = 0.8):
    """对瞬时网络错误重试（坚果云偶发 read timeout / 连接重置）。

    watch 每 10 分钟跑一轮 betssync，一次超时就会漏掉这一轮的台账同步；
    写操作本身幂等（PUT 全量覆盖、GET 只读），重试是安全的。
    4xx/5xx 等 HTTP 状态错误不重试，直接抛给调用方。
    """
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except (httpx.TimeoutException, httpx.TransportError) as exc:
            last = exc
            if i + 1 < attempts:
                time.sleep(base_delay * (i + 1))
    assert last is not None
    raise last


def _mkcol_ok(status: int) -> bool:
    return status in (201, 301, 405)  # 405 = 已存在


def ensure_folders() -> bool:
    """创建同步所需的所有目录（已存在不算错）。"""
    if not enabled():
        return False
    ok = True
    with _client() as client:
        for path in (FOLDER, INBOX, DONE, SNAP_INBOX, SNAP_DONE):
            try:
                resp = client.request("MKCOL", _url(path + "/"))
                if resp.status_code not in (201, 405) and resp.status_code >= 400:
                    # 坚果云对已存在目录也可能返回别的码；只有 5xx 才算真失败
                    if resp.status_code >= 500:
                        ok = False
            except httpx.HTTPError:
                ok = False
    return ok


def _mkdirs(path: str) -> None:
    """逐级 MKCOL 父目录（PUT 到不存在的 collection 会 409）。"""
    parts = path.split("/")
    for i in range(1, len(parts)):
        parent = "/".join(parts[:i])
        try:
            with _client() as client:
                client.request("MKCOL", _url(parent + "/"))
        except httpx.HTTPError:
            pass


def put_text(path: str, text: str) -> bool:
    if not enabled():
        return False

    def _put():
        with _client() as client:
            resp = client.put(_url(path), content=text.encode("utf-8"))
            if resp.status_code in (200, 201, 204):
                return True
            # 父目录不存在 → 逐级创建后重试一次
            _mkdirs(path)
            resp = client.put(_url(path), content=text.encode("utf-8"))
            return resp.status_code in (200, 201, 204)

    return _retry(_put)


def get_text(path: str) -> str | None:
    """返回文件内容；不存在（404）返回 None，其他错误抛异常。"""
    if not enabled():
        return None

    def _get():
        with _client() as client:
            resp = client.get(_url(path))
            if resp.status_code == 404:
                return None
            resp.raise_for_status()
            return resp.text

    return _retry(_get)


def list_files(path: str) -> list[str]:
    """PROPFIND Depth:1，返回该目录下的文件相对路径（不含目录本身）。"""
    if not enabled():
        return []

    def _propfind():
        with _client() as client:
            resp = client.request(
                "PROPFIND",
                _url(path + "/"),
                headers={"Depth": "1", "Content-Type": "application/xml"},
            )
            if resp.status_code in (404,):
                return ""
            resp.raise_for_status()
            return resp.text

    resp_text = _retry(_propfind)
    if not resp_text:
        return []
    hrefs = re.findall(r"<[a-zA-Z0-9]*:?href>\s*([^<]+)\s*</[a-zA-Z0-9]*:?href>", resp_text)
    prefix = re.sub(r"^https?://[^/]+", "", WEBDAV_URL)
    files: list[str] = []
    for href in hrefs:
        href = href.strip()
        # 目录 href 以 / 结尾；必须在 rstrip 之前判断，否则会把 done/ 之类的
        # 子目录当成文件，后续 get_text 会拿到 403/301。
        is_collection = href.endswith("/")
        rel = href[len(prefix):].lstrip("/") if href.startswith(prefix) else href.lstrip("/")
        rel = rel.rstrip("/")
        if is_collection or not rel or rel == path.rstrip("/"):
            continue
        # 只要是目录下的直接子项且不是目录本身
        if "/" not in rel[len(path.rstrip("/")) + 1:] and rel != path.rstrip("/"):
            files.append(rel)
    return files


def move(src: str, dest: str) -> bool:
    if not enabled():
        return False
    with _client() as client:
        resp = client.request("MOVE", _url(src), headers={"Destination": _url(dest)})
        return resp.status_code in (200, 201, 204)
