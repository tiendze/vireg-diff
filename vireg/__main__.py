import sys

from vireg.cli import main

# Windows: khi chuyển qua pipe hoặc ghi ra file, mặc định là cp1252 nên in tiếng Việt sẽ lỗi
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding="utf-8")

raise SystemExit(main())
