"""离线测试：python3 test_transcripts.py。起一个假的 DataXAPI，按真规则记账：
同一个请求编号重发不再收费，可重试的失败不扣也不留，长视频先给凭证、取到文字才收。"""
import csv
import http.server
import io
import json
import os
import runpy
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import warnings
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qsl, urlsplit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import transcripts as app

SPEECH = {"douyin": "0.002", "kuaishou": "0.002", "bilibili": "0.004", "xiaohongshu": "0.02", "wechat_channels": "0.02"}
MINUTE = Decimal("0.0038")
DY, XHS, BV, KS, TT, YT = "7694940173372575014", "6b2b74c70000000014023987", "BV1gjUkzGEjp", "3xzresx7hf3tnvg", "7722259756647288077", "blvm-NcYuoA"
MIX = [f"8.97 复制打开抖音，看看 https://www.douyin.com/video/{DY} 直接看", f"https://www.xiaohongshu.com/explore/{XHS}?xsec_token=AB%3D", f"https://www.bilibili.com/video/{BV}/?spm=1",
       f"https://www.kuaishou.com/short-video/{KS}", f"https://www.tiktok.com/@nasa/video/{TT}?lang=en", f"https://youtu.be/{YT}?si=x"]


def pricing(endpoint):
    platform, *_, action = endpoint.split(".")
    if "transcript" in endpoint and platform in SPEECH:
        return {"price": SPEECH[platform], "per_minute": str(MINUTE), "max_charge": str(Decimal(SPEECH[platform]) + 5 * MINUTE)}
    price = "0.02" if platform in ("xiaohongshu", "wechat_channels") or endpoint == "kuaishou.users.videos.list" else "0.001" if endpoint == "youtube.videos.get" else "0.002"
    return {"price": price, "max_charge": price}


class Fake(http.server.ThreadingHTTPServer):
    """faults：{(接口里的一段, 参数里的一段): [第一次怎么坏, 第二次…]}。seconds：每条视频多长。"""
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.kept, self.bill, self.faults, self.seconds, self.jobs, self.asked = {}, {}, {}, {}, {}, []
        self.posts, self.slow, self.turn, self.moved, self.keys = [], 0, threading.Lock(), None, []
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def total(self):
        return sum(self.bill.values(), Decimal(0))

    def handle_error(self, *_):
        pass

    def answer(self, endpoint, q, key, cap):
        fail = lambda code, retry, charged=False, status=400, **more: (status, {"code": code, "message": code, "message_zh": code, "charged": charged, "retry": retry, **more})
        platform, rule, vid = endpoint.split(".")[0], pricing(endpoint), q.get("id") or q.get("job") or q.get("url") or q.get("username")
        self.asked.append((endpoint, vid, key))
        fault = next((left.pop(0) for (a, b), left in self.faults.items() if a in endpoint and b in json.dumps(q) and left), None)
        if fault in ("rate_limited", "busy", "once"):
            return fail("rate_limited" if fault == "rate_limited" else "upstream_failed", "once" if fault == "once" else "yes", status=429, retry_after_seconds=1)
        if key in self.kept:
            status, body = json.loads(json.dumps(self.kept[key]))
            if status == 200:
                body["meta"].update(replayed=True)
                body["meta"]["billing"]["amount"] = "0"
            return (fault, (status, body)) if fault else (status, body)
        minutes, most = 0, Decimal(rule["max_charge"])
        if "job" in q:
            video, left = self.jobs[q["job"]]
            minutes = -(-self.seconds[video] // 60)
            most = Decimal(rule["price"]) + minutes * MINUTE
        assert most <= cap, f"{endpoint} 最多 {most}，只肯出 {cap}"
        ok = lambda data, cost, **more: (200, {"code": "ok", "data": data, "page": more.get("page", {}), "meta": {"replayed": False, "billing": {"amount": str(cost)}}})
        cost = Decimal(rule["price"])
        if endpoint.endswith("list"):
            at = int(q.get("cursor", 0))
            got = ok({"items": self.posts[at:at + 3]}, cost, page={"next_cursor": str(at + 3) if at + 3 < len(self.posts) else None})
        elif "transcript" not in endpoint:
            got = fail("not_found", "no", True, 404, amount=str(cost)) if vid == "gone" * 2 + "xyz" else \
                ok({"item": {"id": vid, "title": f"title {vid}", "author": {"id": "u1", "username": "u1", "name": "Someone"}, "published_at": "2026-12-20T00:00:00Z", "ext": {"duration": 61}}}, cost)
        elif "job" in q:
            if left:
                self.jobs[q["job"]][1] -= 1
                got = ok({"item": {"status": "processing", "job": q["job"], "retry_after_seconds": 1}}, 0)
            else:
                got = ok({"item": self.words(video, platform, self.seconds[video])}, cost + minutes * MINUTE)
        elif vid.startswith("7000"):
            got = fail("not_found", "no", False, 404, why="no_speech")
        elif vid.startswith("nocap"):
            got = fail("not_found", "no", True, 404, amount=str(cost))
        elif vid.startswith("music"):
            got = ok({"item": {"post_id": vid, "text": "[Music] ♪", "segments": [{"start": 0, "end": 3, "text": "[Music]"}]}}, cost)
        elif platform in SPEECH and self.seconds.get(vid, 60) > 300:
            job = f"tr_{-(-self.seconds[vid] // 60):03d}_{vid}"
            self.jobs[job] = [vid, 1]
            got = ok({"item": {"status": "processing", "post_id": vid, "job": job, "retry_after_seconds": 1}}, 0)
        else:
            seconds = self.seconds.get(vid, 60)
            got = ok({"item": self.words(vid, platform, seconds)}, cost + (-(-seconds // 60) * MINUTE if platform in SPEECH else 0))
        self.kept[key] = got
        spent = Decimal(got[1].get("amount") or 0) if got[0] != 200 else Decimal(got[1]["meta"]["billing"]["amount"])
        if spent:
            self.bill[key] = spent
        return (fault, got) if fault else got

    @staticmethod
    def words(vid, platform, seconds):
        post = {"title": f"标题 {vid}", "author": {"name": "某号"}, "duration": seconds, "url": f"https://example.com/{vid}", "published_at": "2026-12-20T00:00:00Z"}
        return {"status": "done", "post_id": vid, "text": "你好 world", "segments": [{"start": 0.5, "end": 2.25, "text": "你好", "words": [{}]}, {"start": 3, "end": 4, "text": "world"}],
                "ext": {"source": "speech_recognition"} if platform in SPEECH else {}, **({"post": post} if platform in SPEECH else {})}


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def send(self, status, body, cut=0):
        raw = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw[:len(raw) - cut])

    def do_GET(self):
        url, fake = urlsplit(self.path), self.server
        path, q = url.path[4:], dict(parse_qsl(url.query))
        if self.headers["Authorization"]:
            fake.keys.append(self.headers["Authorization"])
            if fake.moved:
                self.send_response(302)
                self.send_header("Location", fake.moved + self.path)
                self.send_header("Content-Length", "0")
                return self.end_headers()
        if path.startswith("catalog/"):
            return self.send(200, {"code": "ok", "data": {"capability": {"pricing": pricing(path.split("/")[-1])}}})
        if path == "calls":
            return self.send(200, {"code": "ok", "data": {"state": "settled", "charged": str(fake.bill.get(q["idempotency_key"], 0))}})
        with fake.turn:
            q.pop("view")
            got = fake.answer(path.replace("/", "."), q, self.headers["Idempotency-Key"], Decimal(self.headers["X-Max-Price"]))
        if fake.slow:
            time.sleep(fake.slow)
        if got[0] == "drop":
            return self.connection.close()
        if got[0] == "cut":
            return self.send(*got[1], cut=5)
        self.send(*got)


class Tests(unittest.TestCase):
    def setUp(self):
        warnings.simplefilter("ignore", ResourceWarning)  # 进程没退出，上一项留下的数据库连接会混进屏幕输出
        self.fake = Fake()
        self.addCleanup(self.fake.server_close)
        self.addCleanup(self.fake.shutdown)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.out, self.login = Path(folder.name) / "out", Path(folder.name) / "login.json"
        self.base = f"http://127.0.0.1:{self.fake.server_port}"

    def run_it(self, *args, key="test"):
        self.said = io.StringIO()
        real = time.sleep
        with patch.object(app, "BASE", self.base + "/v1/"), patch.object(app, "HERE", self.out), patch.object(app.time, "sleep", lambda s: real(min(s, 0.01))), \
                patch.dict(os.environ, {"DATAXAPI_API_KEY": key, "DATAXAPI_CONFIG": str(self.login), "no_proxy": "127.0.0.1"}), patch.object(sys, "argv", ["transcripts.py", *args, "--out", str(self.out)]), \
                redirect_stdout(self.said), redirect_stderr(self.said):
            return app.main()

    def table(self):
        with (self.out / "index.csv").open(encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))

    def test_key_saved_by_the_command_line_or_in_env_file(self):
        self.login.write_text('{"api_key": "from-login"}')
        with patch.dict(os.environ, {"DATAXAPI_API_KEY": "", "DATAXAPI_CONFIG": str(self.login)}), patch.object(app, "HERE", self.login.parent):
            self.assertEqual(app.find_key(), "from-login")
            (self.login.parent / ".env").write_text("# note\nDATAXAPI_API_KEY=\n")
            self.assertEqual(app.find_key(), "from-login")
            (self.login.parent / ".env").write_text("export DATAXAPI_API_KEY='from-file'  # mine\n")
            self.assertEqual(app.find_key(), "from-file")
            os.environ["DATAXAPI_API_KEY"] = "from-shell"
            self.assertEqual(app.find_key(), "from-shell")

    def test_the_address_is_fixed(self):
        with patch.dict(os.environ, {"DATAXAPI_API_BASE": self.base}):
            self.assertEqual(runpy.run_path(str(HERE / "transcripts.py"))["BASE"], "https://api.dataxapi.com/v1/")

    def test_a_redirect_is_not_followed(self):
        other = Fake()
        self.addCleanup(other.server_close)
        self.addCleanup(other.shutdown)
        self.fake.moved = f"http://localhost:{other.server_port}"
        self.assertEqual(self.run_it(MIX[0], key="secret"), 1)
        self.assertTrue(self.fake.keys)
        self.assertEqual((other.keys, other.asked), ([], []))
        self.assertEqual(self.table()[0]["有没有稿"], "这次没取到")

    def test_plan_asks_nothing_that_costs(self):
        self.fake.posts = [{"id": f"{n}" * 11, "type": "video", "title": f"t{n}", "published_at": f"2026-12-{n:02d}T00:00:00Z", "ext": {"duration": 30}} for n in range(1, 5)]
        page, ask = "https://www.youtube.com/@NASA", ["--creator", MIX[3], "--creator", "https://xhslink.com/m/abc", "--latest", "3"]
        self.assertEqual(self.run_it("--plan", page, MIX[0], *ask), 0)
        self.assertEqual((self.fake.asked, self.fake.keys, self.out.exists()), ([], [], False))
        said = self.said.getvalue()
        for part in ("YouTube · https://www.youtube.com/@NASA：列作品每页 $0.002，再转最近 3 条", "快手 · " + MIX[3] + "：列作品每页 $0.02，先查是谁 $0.002",
                     "小红书 · https://xhslink.com/m/abc：列作品每页 $0.02，先查是谁 $0.02", "多长要跑起来才知道，先按 5 分钟以内算", "另加列作品，每页 $0.02、$0.002", "没花钱"):
            self.assertIn(part, said)
        self.assertEqual(self.run_it("--plan", page, MIX[0], *ask, key=""), 0)
        self.assertIn(said.split("以上是报价")[0], self.said.getvalue())  # 有没有 Key，报的是同一个价
        self.assertEqual(self.run_it(page, "--latest", "3"), 0)
        asked, spent = len(self.fake.asked), self.fake.total
        self.assertEqual(self.run_it("--plan", page, "--latest", "3"), 0)
        self.assertIn("最多 $0.00。", self.said.getvalue())  # 取过的算 0
        self.assertEqual(self.run_it("--plan", page, "--latest", "3", "--refresh"), 0)
        self.assertIn("最多 $0.006，另加列作品，每页 $0.002", self.said.getvalue())
        self.assertEqual(self.run_it(page, "--latest", "3"), 0)  # 报价没有动过记录
        self.assertEqual((len(self.fake.asked), self.fake.total), (asked, spent))

    def test_mixed_batch_then_again_costs_nothing(self):
        self.assertEqual(self.run_it("--plan", *MIX), 0)
        self.assertEqual(self.fake.total, 0)
        self.assertEqual(self.run_it(*MIX, "--srt"), 0)
        rows = self.table()
        self.assertEqual([r["平台"] for r in rows], ["抖音", "小红书", "B站", "快手", "TikTok", "YouTube"])
        self.assertEqual({r["有没有稿"] for r in rows}, {"有"})
        self.assertEqual({r["字数"] for r in rows}, {"3"})
        self.assertTrue(all(r["标题"] and r["链接"] and r["时长"] for r in rows))
        self.assertEqual(self.fake.total, Decimal("0.0058") * 2 + Decimal("0.0238") + Decimal("0.0078") + Decimal("0.004") + Decimal("0.003"))
        self.assertIn("[0:01] 你好world", (self.out / rows[0]["文件"]).read_text("utf-8"))
        self.assertIn("00:00:00,500 --> 00:00:02,250", (self.out / f"douyin-{DY}.srt").read_text("utf-8"))
        before, all_md = self.fake.total, (self.out / "all.md").read_text("utf-8")
        asked = len(self.fake.asked)
        self.assertEqual(self.run_it(*MIX), 0)
        self.assertEqual((self.fake.total, len(self.fake.asked), (self.out / "all.md").read_text("utf-8")), (before, asked, all_md))
        self.assertIn("这次花了 $0.00", self.said.getvalue())

    def test_charged_then_line_dropped_is_not_bought_twice(self):
        for how in ("drop", "cut"):
            self.fake.faults = {("douyin", DY): [how] * 3}
        self.assertEqual(self.run_it(*MIX[:2]), 1)
        self.assertIn("这次没取到", [r["有没有稿"] for r in self.table()])
        self.assertEqual(self.run_it(*MIX[:2]), 0)
        self.assertEqual(self.fake.total, Decimal("0.0058") + Decimal("0.0238"))
        self.assertIn("一共 $0.0296", self.said.getvalue())  # 断线那次扣了多少，是查出来的

    def test_killed_in_the_middle(self):
        self.fake.slow = 1.2
        env = {**os.environ, "DATAXAPI_API_KEY": "test", "no_proxy": "127.0.0.1"}
        # 另起的进程里先把请求换到本机的假服务，再照常运行脚本
        swap = f"""import runpy, sys, urllib.request as u
real = u.Request
u.Request = lambda url, **more: real(url.replace("https://api.dataxapi.com", "{self.base}"), **more)
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")"""
        command = [sys.executable, "-c", swap, str(HERE / "transcripts.py"), *MIX, "--out", str(self.out)]
        for stop in (signal.SIGKILL, signal.SIGINT, signal.SIGTERM):
            run = subprocess.Popen(command, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            time.sleep(1.8)
            run.send_signal(stop)
            said = run.communicate()[0].decode()
            self.assertTrue((self.out / "index.csv").exists(), said)
            self.assertEqual("中途被停了" in said, stop != signal.SIGKILL, said)
        self.fake.slow = 0
        self.assertEqual(subprocess.run(command, env=env, capture_output=True).returncode, 0)
        self.assertEqual(self.fake.total, Decimal("0.0502"))
        self.assertEqual({r["有没有稿"] for r in self.table()}, {"有"})

    def test_never_over_the_limit(self):
        links = [f"https://www.douyin.com/video/76949401733725750{n}" for n in range(10, 22)]
        self.fake.faults = {("douyin", "5012"): ["drop"] * 3, ("douyin", "5014"): ["cut"] * 3}
        self.assertEqual(self.run_it(*links, "--max-spend", "0.05", "--parallel", "6"), 1)
        self.assertLessEqual(self.fake.total, Decimal("0.05"))
        self.assertIn("还没取", [r["有没有稿"] for r in self.table()])
        self.assertIn("到上限了", (self.out / "index.csv").read_text("utf-8-sig"))
        self.fake.faults = {}
        self.assertEqual(self.run_it(*links, "--max-spend", "0.2", "--parallel", "6"), 0, self.said.getvalue())
        self.assertEqual(self.fake.total, Decimal("0.0058") * 12)

    def test_long_videos_wait_while_others_go_on(self):
        self.fake.seconds = {BV: 673, DY: 8000}
        creator = [{"id": DY, "type": "video", "url": f"https://www.douyin.com/video/{DY}", "ext": {"duration": 8000}, "published_at": "2026-12-20T00:00:00Z"}]
        self.fake.posts = creator
        self.assertEqual(self.run_it(MIX[2], MIX[5], "https://www.douyin.com/user/MS4wLjABAAAAx"), 0)
        rows = {r["平台"]: r for r in self.table()}
        self.assertEqual((rows["B站"]["有没有稿"], rows["B站"]["时长"]), ("有", "11:13"))
        self.assertIn("超过 2 小时", rows["抖音"]["为什么没有"])
        self.assertEqual(self.fake.total, Decimal("0.004") + 12 * MINUTE + Decimal("0.003") + Decimal("0.002"))

    def test_long_video_over_the_limit_is_named(self):
        self.fake.seconds = {BV: 3600}
        self.assertEqual(self.run_it(MIX[2], MIX[5], "--max-spend", "0.1"), 1)
        self.assertIn("这条最多要 $0.232", self.table()[0]["为什么没有"])
        self.assertEqual(self.table()[1]["有没有稿"], "有")
        self.assertEqual(self.run_it(MIX[2], MIX[5], "--max-spend", "0.4"), 0)

    def test_every_missing_transcript_says_why(self):
        links = ["https://www.douyin.com/video/7000000000000000001", "https://youtu.be/nocapnocap1", "https://youtu.be/musicmusic1", "https://youtu.be/gonegonexyz",
                 f"https://www.bilibili.com/video/{BV}?p=3", "https://example.com/a", "https://www.kuaishou.com/profile/3xabc"]
        self.assertEqual(self.run_it(*links), 0)
        whys = [r["为什么没有"] for r in self.table()]
        for part, why in zip(("没人说话", "没有字幕", "音效", "看不到", "第 3 P", "认不出", "快手"), whys):
            self.assertIn(part, why)
        spent = self.fake.total
        self.assertEqual(self.run_it(*links), 0)
        self.assertEqual(self.fake.total, spent)

    def test_creator_latest_skips_pictures_and_old_pins_and_refresh_sees_new(self):
        post = lambda n, kind="video", **more: {"id": f"{n}" * 11, "type": kind, "title": f"t{n}", "published_at": f"2026-12-{n:02d}T00:00:00Z", "ext": {"duration": 30}, **more}
        self.fake.posts = [post(1, is_pinned=True), post(9), post(8, "image"), post(7), post(6), post(5)]
        self.assertEqual(self.run_it("https://www.youtube.com/@NASA", "--latest", "3"), 0)
        self.assertEqual([r["标题"] for r in self.table()], ["t9", "t7", "t6"])
        self.assertEqual(self.fake.total, Decimal("0.004") + 3 * Decimal("0.002"))
        self.fake.posts.insert(1, post(3) | {"published_at": "2026-12-24T00:00:00Z"})
        self.assertEqual(self.run_it("https://www.youtube.com/@NASA", "--latest", "3"), 0)
        self.assertEqual(self.fake.total, Decimal("0.01"))
        self.assertEqual(self.run_it("https://www.youtube.com/@NASA", "--latest", "3", "--refresh"), 0)
        self.assertEqual([r["标题"] for r in self.table()], ["t3", "t9", "t7"])
        self.assertEqual(self.fake.total, Decimal("0.01") + Decimal("0.004") + Decimal("0.002"))

    def test_a_direct_run_says_the_most_it_can_cost_before_the_first_charge(self):
        self.fake.posts = [{"id": "1" * 11, "type": "video", "title": "t1", "published_at": "2026-12-20T00:00:00Z", "ext": {"duration": 30}}]
        answer, said = self.fake.answer, []
        self.fake.answer = lambda *asked: (said.append(self.said.getvalue()), answer(*asked))[1]
        self.assertEqual(self.run_it("https://www.youtube.com/@NASA", "--latest", "1", "--max-spend", "0.3"), 0)
        for part in ("列作品每页 $0.002，再转最近 1 条", "最多 $0.002，另加列作品，每页 $0.002", "上限 $0.30"):
            self.assertIn(part, said[0])
        self.assertEqual([a[0] for a in self.fake.asked], ["youtube.channels.videos.list", "youtube.videos.transcript.get"])
        self.assertEqual((self.fake.total, len(self.table())), (Decimal("0.004"), 1))
        self.assertEqual(self.run_it("https://www.youtube.com/@NASA", "--latest", "1"), 0)  # 列过的，只报一次
        self.assertEqual((len(said), self.said.getvalue().count("一共 1 条视频")), (2, 1))

    def test_the_table_has_no_formulas(self):
        titles = ["=1+1", " =1+1", "\t+SUM(1)", "-好看", "@小王 看这个", "＝1+1", "-5", "买了, \"真香\"", "3-2=1"]
        self.fake.posts = [{"id": f"{n}" * 11, "type": "video", "title": title, "author": {"name": "=1+1"}, "published_at": f"2026-12-{20 - n}T00:00:00Z", "ext": {"duration": 30}} for n, title in enumerate(titles, 1)]
        self.assertEqual(self.run_it("https://www.youtube.com/@NASA", "--latest", "9"), 0)
        self.assertEqual([r["标题"] for r in self.table()], [f"'{t}" for t in titles[:6]] + titles[6:])
        self.assertEqual({r["作者"] for r in self.table()}, {"'=1+1"})

    def test_creator_from_a_video_link(self):
        self.fake.posts = [{"id": KS, "type": "video", "text": "x", "published_at": "2026-12-20T00:00:00Z"}]
        self.assertEqual(self.run_it("--creator", MIX[3], "--latest", "1"), 0)
        self.assertEqual([a[:2] for a in self.fake.asked][:2], [("kuaishou.videos.get", KS), ("kuaishou.users.videos.list", "u1")])

    def test_busy_service_is_asked_again_and_bad_key_stops(self):
        self.fake.faults = {("youtube.videos.transcript", YT): ["rate_limited"] * 4 + ["busy"], ("douyin", DY): ["once", "once", "once"]}
        self.assertEqual(self.run_it(MIX[5], MIX[0]), 1)
        self.assertEqual([r["有没有稿"] for r in self.table()], ["有", "这次没取到"])
        self.assertEqual(sum(a[1] == DY for a in self.fake.asked), 2)
        self.assertEqual(self.run_it(MIX[5], MIX[0]), 0)

    def test_english_and_no_key(self):
        self.assertEqual(self.run_it(*MIX, "--en", key=""), 0)
        self.assertIn("Get a key", self.said.getvalue())
        self.assertEqual(self.fake.asked, [])
        self.assertEqual(self.run_it(MIX[5], "--en"), 0)
        self.assertEqual((self.table()[0]["transcript"], self.table()[0]["words"]), ("yes", "3"))


if __name__ == "__main__":
    unittest.main()
