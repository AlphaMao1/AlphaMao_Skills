"""Position Thesis Monitor 2.0 CLI. Runs from an explicit persistent workspace."""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys

from engine import Engine, dump, now
from jev_client import JevError, load_key
from source_io import fetch


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan"); p.add_argument("file")
    p = sub.add_parser("ingest"); p.add_argument("case"); p.add_argument("file"); p.add_argument("--as-of", required=True)
    p = sub.add_parser("run"); p.add_argument("case"); p.add_argument("--as-of", required=True)
    p = sub.add_parser("cycle"); p.add_argument("case"); p.add_argument("file"); p.add_argument("--as-of",required=True)
    p = sub.add_parser("status"); p.add_argument("case"); p.add_argument("--as-of")
    p = sub.add_parser("day"); p.add_argument("case"); p.add_argument("--date", required=True)
    p = sub.add_parser("source-status"); p.add_argument("case"); p.add_argument("file")
    p = sub.add_parser("actions"); p.add_argument("case"); p.add_argument("file"); p.add_argument("--as-of", required=True)
    p = sub.add_parser("claim"); p.add_argument("job")
    p = sub.add_parser("complete"); p.add_argument("job"); p.add_argument("file")
    p = sub.add_parser("defer"); p.add_argument("job"); p.add_argument("file")
    p = sub.add_parser("resume"); p.add_argument("job"); p.add_argument("--resolved", action="append", required=True); p.add_argument('--as-of')
    p = sub.add_parser("ack"); p.add_argument("alert"); p.add_argument("--receipt", required=True)
    p = sub.add_parser("export"); p.add_argument("file")
    p = sub.add_parser("restore"); p.add_argument("file")
    p = sub.add_parser("capture"); p.add_argument("case"); p.add_argument("source"); p.add_argument("url")
    p = sub.add_parser("collect-us"); p.add_argument("case"); p.add_argument("source"); p.add_argument("--as-of", required=True)
    p = sub.add_parser("check")
    args = parser.parse_args()
    engine = None
    try:
        engine = Engine(args.workspace)
        if args.command == "plan": result = {"version": engine.add_plan(read(args.file))}
        elif args.command == "ingest": result = {"event_id": engine.ingest(args.case, read(args.file), as_of=args.as_of)}
        elif args.command == "run":
            try: key = load_key(args.workspace / ".secrets" / "typesafe.env")
            except JevError: key = ""
            result = engine.run(args.case, args.as_of, key, progress=lambda p: print(dump({"progress": p}), file=sys.stderr, flush=True))
        elif args.command == 'cycle':
            try:key=load_key(args.workspace / '.secrets' / 'typesafe.env')
            except JevError:key=''
            result=engine.cycle(args.case,args.as_of,key,**read(args.file),progress=lambda p:print(dump({'progress':p}),file=sys.stderr,flush=True))
        elif args.command == "status": result = engine.view(args.case, args.as_of)
        elif args.command == "day":
            from day_view import daily_view
            result = daily_view(engine,args.case,args.date)
        elif args.command == "source-status":
            engine.source_result(args.case, **read(args.file)); result = {"status": "recorded"}
        elif args.command == "actions": result = engine.evaluate_actions(args.case, args.as_of, read(args.file))
        elif args.command == "claim": result = engine.claim_job(args.job)
        elif args.command == "complete": result = engine.complete_job(args.job, read(args.file))
        elif args.command == "defer":
            engine.defer_job(args.job, **read(args.file)); result = {"status": "deferred"}
        elif args.command == "resume":
            engine.resume_job(args.job, args.resolved, args.as_of); result = {"status": "qualified"}
        elif args.command == "ack":
            engine.ack_alert(args.alert, args.receipt); result = {"status": "delivery_recorded"}
        elif args.command == "export":
            Path(args.file).write_text(json.dumps(engine.export(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8"); result = {"status": "exported", "path": args.file}
        elif args.command == "restore":
            engine.restore(read(args.file)); result = {"status": "restored"}
        elif args.command == "capture":
            plan, _ = engine.plan(args.case)
            source = next(s for s in plan["sources"] if s["id"] == args.source)
            from urllib.parse import urlparse
            if not args.url.startswith(source["url_prefix"]): raise ValueError("Capture is outside registered source prefix")
            result = fetch(args.url, [urlparse(source["url_prefix"]).hostname], args.workspace / "captures")
        elif args.command == "collect-us":
            from collect import collect_us
            result = collect_us(engine, args.case, args.source, args.as_of)
        elif args.command == "check":
            load_key(args.workspace / ".secrets" / "typesafe.env")
            result = {"key_configured": True, "key_displayed": False, "api_tested": False, "database": "ready"}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        status=result.get('scan',result).get('status') if isinstance(result,dict) else None
        return 2 if status in {'failed','partial'} else 0
    except (JevError, ValueError, KeyError, OSError, StopIteration):
        print(json.dumps({"status": "not_completed", "error": "Configuration, input, source, or state validation failed. No secret or raw server error was printed."}))
        return 2
    finally:
        if engine: engine.close()


if __name__ == "__main__":
    raise SystemExit(main())
