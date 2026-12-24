"""End-to-end REFS collection against a scripted NOMADS: completeness, revisions, partial publication, deadlines,
malformed responses, empty inventories, recovery and expiry. Uses real GRIB2 messages as fixtures."""
import time
from datetime import datetime, timedelta, timezone

from bench.checks.fakes import MSG_A, MSG_B, NAME, URL, FakeNet, Resp, refs_file, refs_routes
from bench.sources import refs
from bench.store import Store

UTC = timezone.utc
CYC = datetime(2026, 11, 28, 0, tzinfo=UTC)
AHEAD = time.time() + 600
APCP = "APCP:surface:12-18 hour acc fcst:prob >0.254:prob fcst 0/14"
APCP2 = "APCP:surface:12-18 hour acc fcst:prob >6.35:prob fcst 0/14"
OTHER = "REFC:entire atmosphere:18 hour fcst:prob >40:prob fcst 0/14"


def run(tmp, stamp, routes, now=CYC + timedelta(hours=4), deadline=AHEAD):
    store = Store(tmp, stamp, 21, now)
    log, net = {"failures": []}, FakeNet(routes)
    refs.collect(net, store, log, now, deadline)
    recs = store.pending.get("refs", [])
    store.flush({})
    return log, recs, net


def by_type(recs, t):
    return [r for r in recs if r["type"] == t]


def files(msgs, stamp="28-Nov-2026 03:00"):
    blob, idx = refs_file(msgs)
    return {NAME: (blob, idx, stamp)}


def test_complete_collection_of_every_apcp_message(tmp_path):
    log, recs, _ = run(tmp_path, "r1", refs_routes(files([(APCP, MSG_A), (OTHER, MSG_A), (APCP2, MSG_B)])))
    fc = by_type(recs, "forecast")
    assert len(fc) == 2 and {r["descriptor"] for r in fc} == {APCP, APCP2}
    assert fc[0]["valid_start"] == "2026-11-28T12:00:00+00:00" and fc[0]["interval_h"] == 6
    assert by_type(recs, "file")[0]["apcp_records"] == 2
    cov = log["coverage"]["refs"]
    assert cov["complete"] and cov["collected"] == cov["listed_on_server"] == 1


def test_unchanged_file_is_not_refetched_and_revised_file_keeps_old_and_new(tmp_path):
    run(tmp_path, "r1", refs_routes(files([(APCP, MSG_A)])))
    _, recs, net = run(tmp_path, "r2", refs_routes(files([(APCP, MSG_A)])))
    assert URL not in net.calls and URL + ".idx" not in net.calls and not recs      # same listing version: nothing fetched
    _, recs, _ = run(tmp_path, "r3", refs_routes(files([(APCP, MSG_B)], stamp="28-Nov-2026 05:00")))
    fc = by_type(recs, "forecast")
    assert len(fc) == 1 and fc[0]["revision"] and fc[0]["reverts_to_earlier"] is False
    _, recs, _ = run(tmp_path, "r4", refs_routes(files([(APCP, MSG_A)], stamp="28-Nov-2026 06:00")))
    assert by_type(recs, "forecast")[0]["reverts_to_earlier"] is True                # A -> B -> A: all three kept


def test_restamped_file_is_reread_but_unchanged_messages_are_not_rewritten(tmp_path):
    run(tmp_path, "r1", refs_routes(files([(APCP, MSG_A)])))
    _, recs, net = run(tmp_path, "r2", refs_routes(files([(APCP, MSG_A)], stamp="28-Nov-2026 09:00")))
    assert URL in net.calls                                       # re-read: an identical index can hide new bytes
    assert not by_type(recs, "forecast") and by_type(recs, "file")[0]["revision"]


def test_partial_publication_against_the_fixed_inventory(tmp_path):
    late = CYC + timedelta(hours=9)
    log, recs, _ = run(tmp_path, "r1", refs_routes(files([(APCP, MSG_A)])), now=late)
    un = {r["key"] for r in by_type(recs, "unpublished")}
    assert len(un) == 7 * 60 - 1 and "unpublished|file|2026112800|pmmn|f18" not in un
    assert "unpublished|file|2026112800|pmmn|f17" in un
    _, recs, _ = run(tmp_path, "r2", refs_routes(files([(APCP, MSG_A)])), now=late)
    assert not by_type(recs, "unpublished")                                        # declared once
    # before the grace period the same gaps are only "awaiting", never records
    log, recs, _ = run(tmp_path / "early", "r1", refs_routes(files([(APCP, MSG_A)])))
    assert not by_type(recs, "unpublished") and log["coverage"]["refs"]["awaiting_publication"] == 7 * 60 - 1


def test_unpublished_cycle(tmp_path):
    routes = refs_routes(files([(APCP, MSG_A)]), cycle_listed=False)
    _, recs, _ = run(tmp_path, "r1", routes, now=CYC + timedelta(hours=9))
    assert "unpublished|cycle|2026112800" in {r["key"] for r in recs}


def test_deadline_exhaustion_is_incomplete_then_recovered(tmp_path, monkeypatch):
    class Past:                                     # the file loop sees its deadline already gone
        @staticmethod
        def time():
            return 10 ** 12
    monkeypatch.setattr(refs, "time", Past)
    store = Store(tmp_path, "r1", 21, CYC + timedelta(hours=4))
    log = {"failures": []}
    refs.collect(FakeNet(refs_routes(files([(APCP, MSG_A)]))), store, log, CYC + timedelta(hours=4), 10 ** 11)
    cov = log["coverage"]["refs"]
    assert cov["reason"] == "time limit" and not cov["complete"] and cov["outstanding"] == 1
    assert by_type(store.pending["refs"], "deferred") and not by_type(store.pending["refs"], "forecast")
    store.flush({})
    monkeypatch.undo()
    log, recs, _ = run(tmp_path, "r2", refs_routes(files([(APCP, MSG_A)])))
    assert by_type(recs, "forecast") and by_type(recs, "recovered") and log["coverage"]["refs"]["complete"]


def test_malformed_range_response_is_failed_not_collected_then_recovers(tmp_path):
    blob, idx = refs_file([(APCP, MSG_A), (APCP2, MSG_B)])
    routes = refs_routes({NAME: (blob, idx, "28-Nov-2026 03:00")})
    routes[URL] = lambda url, h: Resp(206, blob[:1000])                             # truncated range
    log, recs, _ = run(tmp_path, "r1", routes)
    assert not by_type(recs, "forecast") and not by_type(recs, "file") and by_type(recs, "failed")
    assert not log["coverage"]["refs"]["complete"]
    log, recs, _ = run(tmp_path, "r2", refs_routes({NAME: (blob, idx, "28-Nov-2026 03:00")}))
    assert len(by_type(recs, "forecast")) == 2 and by_type(recs, "recovered")


def test_full_body_answer_to_a_range_request_is_sliced(tmp_path):
    blob, idx = refs_file([(OTHER, MSG_B), (APCP, MSG_A)])
    routes = refs_routes({NAME: (blob, idx, "28-Nov-2026 03:00")})
    routes[URL] = lambda url, h: Resp(200, blob)                                    # server ignored Range
    _, recs, _ = run(tmp_path, "r1", routes)
    fc = by_type(recs, "forecast")
    import hashlib
    assert len(fc) == 1
    assert fc[0]["sha256"] == hashlib.sha256(MSG_A).hexdigest()


def test_garbage_bytes_are_rejected(tmp_path):
    blob, idx = refs_file([(APCP, b"<html>oops</html>" + b"x" * 100)])
    _, recs, _ = run(tmp_path, "r1", refs_routes({NAME: (blob, idx, "28-Nov-2026 03:00")}))
    assert by_type(recs, "failed") and not by_type(recs, "file")


def test_empty_precipitation_inventory_is_not_collected(tmp_path):
    _, recs, _ = run(tmp_path, "r1", refs_routes(files([(OTHER, MSG_A)])))
    assert not by_type(recs, "file") and "no precipitation" in by_type(recs, "failed")[0]["what"]


def test_window_inconsistent_with_forecast_hour_is_rejected(tmp_path):
    _, recs, _ = run(tmp_path, "r1", refs_routes(files([("APCP:surface:0-1 hour acc fcst:x", MSG_A)])))
    assert not by_type(recs, "file") and "inconsistent" in by_type(recs, "failed")[0]["what"]


def test_published_but_never_collected_then_gone_is_expired(tmp_path):
    store = Store(tmp_path, "r1", 21, CYC + timedelta(hours=4))
    store.listed("refs", URL)                                                       # seen listed, never collected
    store.flush({})
    log, recs, _ = run(tmp_path, "r2", refs_routes({}))                             # cycle listed, file gone
    assert "expired|file|" + URL in {r["key"] for r in recs}


def test_ffri_without_precipitation_at_an_off_hour_is_collected_but_not_at_a_due_hour(tmp_path):
    import bench.checks.fakes as fk
    off = "refs.t00z.ffri.f04.conus.grib2"
    due = "refs.t00z.ffri.f06.conus.grib2"
    blob, idx = refs_file([(OTHER, MSG_A)])
    _, recs, _ = run(tmp_path, "r1", refs_routes({off: (blob, idx, "28-Nov-2026 03:00"), due: (blob, idx, "28-Nov-2026 03:00")}))
    got = {r["key"]: r for r in recs}
    assert got["file|" + fk.DIR + off]["apcp_records"] == 0
    assert "file|" + fk.DIR + due not in got and "failed|file|" + fk.DIR + due in got


# --- Issue #57: REFS eas / ffri / prob write their 24-h windows in days at f24 and f48 ------------------------------
# Inventory descriptors copied verbatim from files NOMADS published and the collector rejected (Dec 23-24 2026);
# messages from fixtures/make_refs_grib2.py, coded the same way (template 4.9, window in day units).
from bench.checks.fakes import FIX, DIR  # noqa: E402

DAY_F24 = (FIX / "refs_day_0_1.grb").read_bytes()
DAY_F48 = (FIX / "refs_day_1_2.grb").read_bytes()
HOUR_F24 = (FIX / "refs_hour_23_24.grb").read_bytes()
HOUR_F48 = (FIX / "refs_hour_47_48.grb").read_bytes()
EAS_DAY = "APCP:surface:0-1 day acc fcst:prob >2.54:prob fcst 0/14:process=197"
EAS_HOUR = "APCP:surface:23-24 hour acc fcst:prob >0.254:prob fcst 0/14:process=197"
FFRI_DAY = "APCP:surface:0-1 day acc fcst:prob >1:prob fcst 0/14:Neighborhood Probability"
PROB_DAY48 = "APCP:surface:1-2 day acc fcst:prob >12.7:prob fcst 0/13:Neighborhood Probability"
PROB_HOUR48 = "APCP:surface:47-48 hour acc fcst:prob >0.254:prob fcst 0/13:Neighborhood Probability"
EAS24, FFRI24, PROB48 = "refs.t00z.eas.f24.conus.grib2", "refs.t00z.ffri.f24.conus.grib2", "refs.t00z.prob.f48.conus.grib2"


def day_files():
    out = {}
    for name, msgs in [(EAS24, [(EAS_HOUR, HOUR_F24), (OTHER, MSG_A), (EAS_DAY, DAY_F24)]),
                       (FFRI24, [(FFRI_DAY, DAY_F24)]),
                       (PROB48, [(PROB_HOUR48, HOUR_F48), (PROB_DAY48, DAY_F48)])]:
        blob, idx = refs_file(msgs)
        out[name] = (blob, idx, "28-Nov-2026 03:00")
    return out


def test_day_unit_windows_are_collected_with_their_native_meaning(tmp_path):
    log, recs, _ = run(tmp_path, "r1", refs_routes(day_files()))
    fc = {r["descriptor"]: r for r in by_type(recs, "forecast") if r["url"] == DIR + EAS24}
    assert set(fc) == {EAS_HOUR, EAS_DAY}                       # the whole file, hourly and daily messages alike
    d = fc[EAS_DAY]
    assert (d["valid_start"], d["valid_end"], d["interval_h"]) == ("2026-11-28T00:00:00+00:00", "2026-11-29T00:00:00+00:00", 24)
    assert d["window_native"] == "0-1 day acc fcst" and d["issued"] == "2026-11-28T00:00:00+00:00" and d["fh"] == 24
    assert d["threshold"] == {"op": ">", "value": 2.54, "text": "prob >2.54"}           # statistical meaning as issued
    assert d["key"] == f"refs|eas|2026112800|{EAS_DAY}" and d["block_cell"]["value"] == 42.0
    h = fc[EAS_HOUR]
    assert (h["valid_start"], h["interval_h"], h["window_native"]) == ("2026-11-28T23:00:00+00:00", 1, "23-24 hour acc fcst")
    p48 = {r["descriptor"]: r for r in by_type(recs, "forecast") if r["url"] == DIR + PROB48}
    assert (p48[PROB_DAY48]["valid_start"], p48[PROB_DAY48]["valid_end"]) == ("2026-11-29T00:00:00+00:00", "2026-11-30T00:00:00+00:00")
    assert p48[PROB_DAY48]["threshold"]["value"] == 12.7 and p48[PROB_HOUR48]["interval_h"] == 1
    ff = [r for r in by_type(recs, "forecast") if r["url"] == DIR + FFRI24]
    assert len(ff) == 1 and ff[0]["interval_h"] == 24 and ff[0]["threshold"]["value"] == 1.0
    assert not by_type(recs, "failed") and log["coverage"]["refs"]["complete"]
    assert {r["key"]: r["apcp_records"] for r in by_type(recs, "file")} == {
        "file|" + DIR + EAS24: 2, "file|" + DIR + FFRI24: 1, "file|" + DIR + PROB48: 2}


def test_file_failed_under_the_old_reading_is_recovered(tmp_path):
    store = Store(tmp_path, "r0", 21, CYC + timedelta(hours=4))
    for name in (EAS24, FFRI24, PROB48):
        store.listed("refs", DIR + name)
        store.declare("refs", "failed", f"file|{DIR}{name}", {"what": "accumulation window missing or inconsistent with "
                                                                       "the file's forecast hour", "url": DIR + name})
    store.flush({})
    _, recs, _ = run(tmp_path, "r1", refs_routes(day_files()))
    assert {r["key"] for r in by_type(recs, "recovered")} == {f"recovered|file|{DIR}{n}" for n in (EAS24, FFRI24, PROB48)}


def test_day_window_that_does_not_end_at_the_forecast_hour_is_still_rejected(tmp_path):
    blob, idx = refs_file([(PROB_DAY48, DAY_F48)])                     # "1-2 day" (ends at 48 h) inside an f24 file
    _, recs, _ = run(tmp_path, "r1", refs_routes({EAS24: (blob, idx, "28-Nov-2026 03:00")}))
    assert not by_type(recs, "file") and "inconsistent" in by_type(recs, "failed")[0]["what"]


def test_decoded_window_must_agree_with_the_inventory(tmp_path):
    blob, idx = refs_file([(EAS_DAY, DAY_F48)])                        # inventory says 0-1 day, bytes say 24-48 h
    _, recs, _ = run(tmp_path, "r1", refs_routes({EAS24: (blob, idx, "28-Nov-2026 03:00")}))
    assert not by_type(recs, "file") and "endStep" in by_type(recs, "failed")[0]["what"]


def test_unsupported_window_unit_is_rejected_not_guessed(tmp_path):
    blob, idx = refs_file([("APCP:surface:0-1 month acc fcst:prob >2.54:prob fcst 0/14", DAY_F24)])
    _, recs, _ = run(tmp_path, "r1", refs_routes({EAS24: (blob, idx, "28-Nov-2026 03:00")}))
    assert not by_type(recs, "file") and by_type(recs, "failed")
