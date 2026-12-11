# Threat modeling STRIDE -- boundary register validator + gradient scorer
# SCOPE: LAB-ONLY / EDUCATIONAL. Runs against an embedded boundary register
#        shaped like the artifact a real modeling session produces. No
#        network activity, no target system contacted.
# WHAT IT PROVES:
#   1. The boundary inventory is the real artifact of a STRIDE session, and
#      it can be validated mechanically: every row needs a named crossing
#      principal, a trust-gradient score, and at least one STRIDE question
#      with an answer -- rows missing these are the ones findings grow from.
#   2. Shallow gradients are where findings recur: a boundary whose only
#      control is one network ACL (gradient score high = steep slope from
#      the defender's side... inverted here: LOW control depth = shallow
#      climb for the attacker) predicts the recurring endpoint findings.
#   3. Staleness is detectable: rows whose last-review date or trigger
#      reference is missing convert "the model is stale" into a countable
#      defect with an owner.
# EXPECTED OUTPUT (verified by running this script):
#   REGISTER: 4 boundaries reviewed
#     [PASS] admin-VPN -> billing-api     gradient 3/5  6 STRIDE answers
#     [FAIL] partner-b2b -> orders-api    gradient 1/5  no crossing principal; ...
#     [FAIL] ci-runner -> prod-k8s        gradient 0/5  no STRIDE answers; ...
#     [PASS] user-web -> session-store    gradient 3/5  6 STRIDE answers
#   STALENESS: 1 rows without last-review, 2 without change trigger
#   PREDICTION: 2 shallow-gradients -> expect recurring endpoint findings there
#
# Usage: python threat-modeling-stride-notes-poc.py            (fixture demo)
#        python threat-modeling-stride-notes-poc.py --selftest (asserts output)

import sys
from datetime import date

# A boundary register row: what a disciplined session writes down. controls
# are the layers an attacker must cross, deepest last; gradient_score is the
# count of independent controls (1 network ACL = 1, which is the pathology).
REGISTER = [
    {"name": "admin-VPN -> billing-api", "crosser": "ops SSO group "
     "billing-admins (MFA)", "controls": ["network ACL", "mTLS",
     "app-level RBAC"], "stride": {"S": "cert-bound client identity",
     "T": "mTLS + request signing", "R": "API gateway logs with principal",
     "I": "response filtering by role", "D": "per-principal rate limit",
     "E": "no cross-group roles"}, "last_review": "2026-09-01",
     "trigger": "quarterly review"},
    {"name": "partner-b2b -> orders-api", "crosser": None,
     "controls": ["IP allowlist"], "stride": {"S": None, "T": None,
     "R": "perimeter firewall logs", "I": None, "D": None, "E": None},
     "last_review": "2025-11-12", "trigger": None},
    {"name": "ci-runner -> prod-k8s", "crosser": "CI OIDC role "
     "(sub condition unverified)", "controls": [],
     "stride": {}, "last_review": None, "trigger": None},
    {"name": "user-web -> session-store", "crosser": "end-user session "
     "cookie (HttpOnly, SameSite=Lax)", "controls": ["web app authz layer",
     "store-side per-user scoping", "session binding"],
     "stride": {"S": "session binding to TLS channel", "T": "store validates "
     "token signature", "R": "store audit log", "I": "field-level scoping",
     "D": "connection caps", "E": "no admin verbs on user path"},
     "last_review": "2026-10-20", "trigger": "session schema change"},
]

STRIDE_KEYS = set("STRIED")

def gradient_depth(row):
    return len(row["controls"])

def validate(row):
    defects = []
    if not row["crosser"]:
        defects.append("no crossing principal")
    if len(row["stride"]) < len(STRIDE_KEYS) or \
            any(not v for v in row["stride"].values()):
        defects.append("incomplete STRIDE answers" if row["stride"]
                       else "no STRIDE answers")
    if not row["last_review"]:
        defects.append("no last-review date")
    if not row["trigger"]:
        defects.append("no change trigger")
    return defects

def main():
    print("REGISTER: %d boundaries reviewed" % len(REGISTER))
    shallow = []
    for row in REGISTER:
        defects = validate(row)
        g = gradient_depth(row)
        if g <= 1:
            shallow.append(row["name"])
        status = "[PASS]" if not defects else "[FAIL]"
        print("  %s %-28s gradient %d/5  %s"
              % (status, row["name"], g,
                 "; ".join(defects) if defects else
                 "%d STRIDE answers" % len(STRIDE_KEYS)))
    stale = sum(1 for r in REGISTER if not r["last_review"])
    notrig = sum(1 for r in REGISTER if not r["trigger"])
    print("STALENESS: %d rows without last-review, %d without change trigger"
          % (stale, notrig))
    print("PREDICTION: %d shallow-gradients -> expect recurring endpoint "
          "findings there" % len(shallow))
    # The trust-gradient read: gradient depth 1 or 0 means one firewall rule
    # or one credential is all that separates the trust levels, so endpoint
    # bugs on either side become crossing bugs. Fix the gradient once.

def selftest():
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        main()
    out = buf.getvalue()
    assert "no crossing principal" in out
    assert "ci-runner -> prod-k8s" in out and "gradient 0/5" in out
    assert "2 shallow-gradients" in out
    print("selftest OK")

if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
    else:
        main()
