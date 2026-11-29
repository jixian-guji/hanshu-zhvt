# -*- coding: utf-8 -*-
"""《汉书》120 篇单篇全量编译：严格串行、ASCII jobname、每篇两遍。"""
import io
import os
import json
import shutil
import subprocess
import datetime

ROOT = r"C:\Users\Administrator\Desktop\LaTex\汉书"
OUT = os.path.join(ROOT, "汉书定稿")
BUILD = os.path.join(ROOT, "_build")
LOGS = os.path.join(BUILD, "compile_logs")
os.makedirs(LOGS, exist_ok=True)

# 编译依赖（与《史记》定稿同一份）
SJ = r"C:\Users\Administrator\Desktop\LaTex\史记\史记定稿"
for f in ("zhvt-classic.cls", "yshs.png"):
    for d in (OUT, LOGS):
        dst = os.path.join(d, f)
        if not os.path.exists(dst):
            shutil.copy2(os.path.join(SJ, f), dst)

meta = json.load(io.open(os.path.join(BUILD, "hanshu_meta.json"), encoding="utf-8"))
begin = datetime.datetime.now()
ok = skip = fail = 0
for m in meta:
    job = "hs%03d" % m["no"]
    pdf = os.path.join(OUT, m["file"] + "_竖排_印章.pdf")
    if os.path.exists(pdf) and os.path.getsize(pdf) > 8000:
        skip += 1
        continue
    tex = m["file"] + ".tex"
    rc_all = 0
    for rnd in (1, 2):
        # ★ 零删除：所有中间产物（aux/out/toc/log/pdf）由 xelatex 直接写入 LOGS，
        #   交付目录只留最终 PDF，避开沙箱批量删除保护。
        r = subprocess.run(
            ["xelatex", "-jobname=" + job, "-output-directory=" + LOGS,
             "-interaction=nonstopmode", "-halt-on-error", tex],
            cwd=OUT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        log = r.stdout.decode("utf-8", errors="replace")
        if r.returncode != 0 or "Output written" not in log:
            io.open(os.path.join(LOGS, job + "_stdout.log"), "w",
                    encoding="utf-8").write(log)
            rc_all = 1
            break
    tmp = os.path.join(LOGS, job + ".pdf")
    if rc_all or not os.path.exists(tmp):
        print("[FAIL] %3d %s" % (m["no"], m["file"]), flush=True)
        fail += 1
        continue
    shutil.copy2(tmp, pdf)
    ok += 1
    if ok % 10 == 0:
        print("[%s] %3d/120 完成  %s" % (datetime.datetime.now().strftime("%H:%M:%S"),
                                          ok + skip, m["file"]), flush=True)
print("DONE 成功 %d / 跳过 %d / 失败 %d，耗时 %s" %
      (ok, skip, fail, datetime.datetime.now() - begin), flush=True)
