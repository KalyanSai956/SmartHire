"""Run only via python -m bench.server. No production bypass flag."""

if __name__ == "__main__":
    from pathlib import Path

    import uvicorn

    from bench.local import resume, setup

    user = setup()
    from backend import main, store

    Path("bench/synthetic.docx").write_bytes(resume())
    main.app.dependency_overrides[main.get_current_user] = lambda: user
    main.svc.groq = lambda task,payload: {}

    main.app.router.routes[:] = [r for r in main.app.routes if r.path != "/api/account"]

    def reserve(user, run=None):
        if run is None:
            return {"left": 2, "reset": "2027-01-01"}
        with store.pool().connection() as db:
            db.execute(
                "insert into smarthire.usage values(%s,'bench','bench',current_date,now()+interval '10 minutes')",
                (run,),
            )

    store.quota = reserve
    uvicorn.run(
        main.app, host="127.0.0.1", port=18104, access_log=False, log_level="warning"
    )
