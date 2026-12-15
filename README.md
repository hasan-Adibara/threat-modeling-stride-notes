# Threat modeling with STRIDE: interrogate boundaries, not categories

Threat modeling is the cheapest hour in an engagement and the one most teams skip. A scan tells you what is broken today; a model tells you where the architecture will keep producing breakage no matter how many findings you fix. These notes describe the STRIDE workflow I run before touching a web estate or a telecom core segment, tuned by what has actually produced findings -- who in your estate can say, today, what authenticates the CI runner to production?

The mental model that keeps the method honest is the trust gradient: every system is a terrain of trust levels, and every boundary is a slope between them. Attackers do not attack categories -- they climb gradients, moving from low-trust to high-trust one slope at a time, and each STRIDE letter describes a different way to climb (spoofing fakes the credential the slope asks for, tampering moves data across it, elevation jumps it entirely). The model earns its keep in one specific way: it predicts *where* findings will recur. A boundary with a shallow gradient (network ACL only between admin VPN and billing API) is a slope attackers climb forever, and the recurring endpoint-level findings on that boundary are symptoms of the gradient, not of the endpoints. Fix the gradient once or fix the endpoints forever -- the model is what tells you which situation you are in.

## Where threat modeling actually fails

The common failure is the modeling session that becomes an architecture review. Eight engineers, two hours, one whiteboard, and the output is a beautiful diagram of the system as the lead architect wishes it existed. The security analysis never starts because the group ran out of time arguing about queue names. I now timebox ruthlessly: sixty to ninety minutes per system, one facilitator who owns the marker, and a hard rule that disagreements get logged as open questions rather than resolved in the room.

The opposite failure is the model nobody uses afterward -- forty threats in a spreadsheet, none of which appear in any test plan, backlog, or risk register. A threat without an owner and a verification method is decoration. The session is not finished until every threat is mapped to a test case in the pentest plan, a ticket in the engineering backlog, or an explicit acceptance by a named risk owner with a review date.

The third failure is modeling at the wrong altitude: one diagram for a 5G core with hundreds of network functions is unreadable, one for a three-tier web app is trivial. I model at two levels -- a context diagram showing boundaries with the outside world that leadership can read, and a container diagram showing internal boundaries that the test team works from. The 3GPP TS 23.501 figures are a decent starting skeleton for telecom work.

## STRIDE as a boundary interrogation technique

STRIDE works when you stop treating it as six categories to brainstorm and start treating it as a checklist interrogating each boundary in turn. For every crossing, I ask the six questions mechanically: what does spoofing look like here, what can be tampered with in transit or at rest, what repudiation is possible if either side lies, what is disclosed if this channel or store leaks, what happens if this service is denied, and what does elevation of privilege mean given who is on each side. Applied to a telecom core, the N2 (gNB to AMF, NGAP over SCTP) and N4 (SMF to UPF, PFCP) questions alone surface findings that scans never will: an SBA interface (NRF-registered HTTP/2 services on the 5G service-based architecture) trusting network-layer isolation as its only authentication is a spoofing and elevation finding waiting for one misconfigured route. Applied to a web estate, the edge between the session store and the application decides whether repudiation is even meaningful.

STRIDE's value is not the taxonomy, it is the completeness guarantee. Human brainstorming finds the threats the room finds interesting; a mechanical per-boundary walk finds the boring ones, and the boring ones are where incidents actually happen.

## The operator's decision path

Fork one: model the whole system or the boundaries with gradients. The tempting option is the whole system, because partial models feel incomplete. Wrong turn in practice -- a full-system walk at ninety minutes produces one shallow pass over forty boundaries, every question answered "depends." The productive sequence: enumerate all boundaries cheaply (the inventory table), then spend the deep interrogation budget on the handful with shallow gradients and high-value assets behind them. Depth on five boundaries beats uniform shallowness on forty.

Fork two, during the session: resolve disagreements about how the system works or log them. The tempting option is resolving, because the room contains the people who know and fifteen minutes settles it. Wrong turn -- those discussions are where the ninety-minute timebox dies, and the *fact of the disagreement* is itself a finding: if the engineers in the room cannot agree what authenticates a crossing, no attacker will struggle to find the truth by probing. Log the open question, assign it an owner and a date, and move to the next boundary.

Fork three, at model-to-test handoff: test the modeled threats or let the pentest follow its usual flow. The tempting option is letting the pentest flow naturally, because testers trust their instinct. Wrong economics -- the model is a prioritization instrument, and ignoring it throws away the one artifact that predicts where findings concentrate. The handoff I insist on: every boundary with a gap in its authentication or authorization column becomes at least one test case, and the testers start there. In my engagements the model-driven cases produce findings at roughly triple the rate of the unguided cases.

## The boundary inventory is the real artifact

The output I care about most is not the threat list -- it is the enumerated set of boundaries with an explicit answer for each: what authenticates this crossing, what authorizes it, and what evidence it generates. The inventory table is the artifact I hand the test team:

```
    | Boundary                      | Authenticates via        | Authorizes via        | Evidence produced     |
    |-------------------------------|--------------------------|-----------------------|-----------------------|
    | Partner IdP -> account svc    | OIDC issuer metadata     | audience claim        | token audit log       |
    | gNB -> AMF (N2)               | IPsec/SCTP association   | PLMN config           | AMF traces            |
    | CI runner -> artifact reg     | OIDC federation          | repo/ref condition    | registry pull logs    |
    | Admin VPN -> billing API      | none (network ACL only)  | source IP range       | none -- gap           |
```

The row with a gap in the last two columns is the pentest plan. When I run the pentest that follows, my test plan is derived directly from that inventory, and the findings map back to boundaries, which changes how clients consume them. A finding stated as "the ID token is accepted from any issuer" is a patch request; the same finding stated as "the boundary between the partner IdP and the account service authenticates the issuer, not the audience" is an architecture decision. If a boundary has no authentication answer at all, fixing one endpoint on it produces a whack-a-mole pattern the client will be paying for indefinitely.

## The arithmetic of modeling cost and yield

The numbers justify the discipline, so I compute them in every pitch. Session cost: two hours with eight senior engineers is roughly sixteen person-hours -- against a single avoided incident or even a single avoided pentest week, the ratio is comfortably over 10:1. Completeness yield: a mechanical six-question walk over 20 boundaries generates 120 question-boundary pairs; in my sessions, roughly one in ten produces an answer someone in the room cannot give -- and every "cannot answer" is either a documentation gap or a live design gap, both worth a ticket. Decay arithmetic: architecture changes quarterly at most organizations, so a one-time model is materially wrong within 90-180 days; the trigger-based re-walk of only changed boundaries costs 1-2 hours per trigger, versus the 16-hour full rebuild. Threat-to-finding conversion: on my last several engagements, boundaries with explicit gaps in the inventory table produced findings at every boundary tested; boundaries with solid answers produced findings in a minority of cases. That differential is the argument that ends the "threat modeling is ceremony" objection in the room.

## Telecom-specific notes

Operator core networks reward threat modeling disproportionately because so much of the exposure is inter-provider trust. Roaming interfaces (the N32 SEPP-to-SEPP edge in 5G, the Diameter-based S6a/S8 and legacy GTP-C in the packet core), diameter-legacy interconnects, and the SBA service mesh each carry a different assumption about who is on the other side, and those assumptions were written in different decades. I keep the STRIDE walk honest by anchoring each boundary to the standard's own security requirements -- TS 33.210 for network domain security, TS 33.501 for 5G -- and then asking which of them the deployment actually implemented. The gap between the two is the finding, and it is usually a config item, not a CVE. For the web estate the same anchoring applies to the OAuth/OIDC specifications' own security considerations (RFC 6749 section 10, the OIDC core spec's redirect-uri requirements), which most deployments have read partially at best.

## Change over time: re-modeling as a control

The threat model decays at exactly the rate the architecture changes, which is why a one-time modeling workshop is not a control -- it is a photograph. I tie re-modeling to triggers rather than calendars: a new boundary (a partner integration, an acquisition's estate, a new interconnect with a roaming partner), a migration (cloud move, SSO replacement, core network function swap), or an incident anywhere in the sector that touches a boundary you share. Each trigger gets a short re-walk of only the changed boundaries, not the whole model, which keeps the cost low enough that teams actually do it.

The telecom estates I assess decay fastest, because interconnect and roaming topology shifts quarterly, and a model that treats a partner's network as trusted is quietly wrong within months. The model's value is measured at the moment of change, not at creation -- organizations that re-model on triggers catch the boundary that arrived with nobody assigned to authenticate it, which is precisely the gap that an attacker enumerates first. The re-modeling trigger that keeps the model honest is a diff, and it should be scripted:

```
    # quarterly: model's boundary inventory vs deployed reality
    diff <(grep -oP '^\| \K[^|]+' model-boundaries.md | sort -u) \
         <(kubectl get svc -A -o \
           jsonpath='{range .items[*]}{.metadata.namespace}{"/"}{.metadata.name}{"\n"}{end}' | sort -u)
```

## Failure modes of the model itself

The artifacts fail in readable ways. The diff that shows nothing while the architecture changed: the model's boundary list uses system names and the CMDB uses service names, so the diff compares vocabulary, not reality -- the right recovery is normalizing on endpoints and CIDRs before comparing. The inventory row that answers "authenticates via IPsec" for a boundary where the tunnel exists but the policy permits any-to-any: authentication present, authorization absent -- the tell is a row whose authorization column says "source IP range" for anything cross-organizational. The session that produces zero open questions: either the room is genuinely expert (rare) or nobody wanted to admit ignorance in front of the lead architect (common) -- the right recovery is a silent follow-up round where engineers answer the six questions individually, in writing. And the quietest failure: the model exists, is current, is accurate -- and lives in a Confluence page the pentest team has never seen. The tell is a test plan that rediscovers boundaries the model already enumerated. Store the inventory where the testers work.

## What stale models leave observable

The detection angle for threat modeling is meta but real. The model's own artifacts generate telemetry about the organization's blind spots, and none of it requires a sensor you do not already have:

| Signal | Artifact / telemetry | Meaning | Noise |
|---|---|---|---|
| Deployed service absent from model | CMDB vs diagram diff | unexamined boundary in production | low |
| Boundary row with no auth answer | the inventory table itself | standing design gap | near zero |
| Model older than latest major change | document date vs release history | decayed map | low |
| Threats with no ticket or owner | tracker cross-reference | decoration, not program | near zero |
| Finding class recurring on one boundary | pentest findings by boundary | patch-level fixes on a design gap | low |

A story that explains why I trust the diff more than the diagram: on one assessment, the client's threat model was genuinely good -- three years old. In those three years they had added a partner federation, moved two services into a cloud tenancy, and replaced their SSO vendor. None of the three appeared in the model, and all three held the engagement's most serious findings, each on a boundary whose authentication answer was "the way it used to work". That model was accurate for an architecture that no longer existed -- more dangerous than no model, because it reads as coverage. Since then I open every threat-modeling engagement by diffing the diagram against the CMDB.

## The Dialectic

Objection one: "STRIDE is dated -- modern practice uses attack trees or risk frameworks." The taxonomy is dated; the walk is not, and the walk pays. The six questions are a completeness check on boundaries, and no replacement framework has improved on mechanical completeness against brainstorming selection bias. I have run attack trees on telecom interconnects; they produce the same shallow-gradient boundaries the six questions flag in a tenth of the time. Objection two: "Threat modeling cannot keep up with continuous deployment." True for the workshop model -- which is why re-modeling is trigger-based and diffed: the model that updates on deployment events keeps pace with the pipeline. Objection three, the sharpest: "This is security theater for enterprises that can just pentest instead." The arithmetic answers it: a pentest finds the gaps the tester thinks to probe, and the inventory tells the tester which probes matter. The two are not substitutes -- the model is the pentest targeting system, and running one without the other is paying for ammunition and skipping the map.

## The End-to-End Trace

One session, from booking to backlog. Minutes one through fifteen: boundary enumeration only -- every crossing written to the inventory table, no threats discussed; twenty-three boundaries for a mid-size SaaS estate. Minutes fifteen through sixty: the six questions per boundary, weighted -- the deep budget goes to five shallow-gradient boundaries, the rest get mechanical passes. Minute forty-one: the pivot -- the partner-IdP authorization column reads "audience claim," and the owning engineer says the audience check was removed during an upgrade "temporarily" fourteen months ago. Logged as an open question with an owner and a date, not resolved in the room. Minute seventy-five: the CI-runner-to-registry row answers "OIDC federation" for authentication and nothing for authorization -- wildcard repo pattern, no owner. Minutes eighty through ninety: every gap mapped to a test case in the pentest plan; the open questions mapped to tickets. The following pentest found three findings on the partner-IdP boundary and one on the CI row -- four findings predicted by two table rows, at a cost of ninety minutes.

## The Actor-Tier Analysis

How each tier meets the model.

| Actor tier | Boundary behavior | What they exploit | What the model denies them |
|---|---|---|---|
| opportunistic scanner | probes the outermost edge only | default-exposed surfaces | edge boundary answers in the inventory |
| organized intrusion actor | climbs gradients one slope at a time | shallow-gradient internal boundaries | gradient weighting in the test plan |
| compromised partner | arrives already inside a trusted crossing | over-trusted federation edges | per-boundary authorization answers |
| malicious insider | uses legitimate crossings abusively | crossings with evidence column gaps | the evidence-produced column |

The scanner tier never crosses a boundary, which is why perimeter-only modeling looks adequate right up until the organized tier arrives and starts climbing. The partner tier is the telecom nightmare and the web-estate reality alike -- a compromised partner is a trusted crossing turned hostile, and the model forces the authorization question before the compromise rather than after. Prioritization follows gradient depth: the shallowest gradient with the highest-value asset gets the deep budget, and the tier clients worry least about (partner, insider) is usually the one their inventory answers least well.

## The Detection Rule

The stale-model section deserves an operational statement. Condition: any of the following -- a deployed service absent from the model's boundary inventory (CMDB-to-model diff), a boundary row with an empty authentication or authorization column, a model older than the last major architecture change, or a pentest finding class recurring on one boundary more than twice. Threshold: any condition triggers a re-model of the affected boundaries; the recurring-finding condition also escalates the boundary to the top of the next pentest plan. Pairs with the scripted diff (normalized on endpoints and CIDRs, run quarterly) and the tracker cross-reference -- threats without tickets are counted, and the count goes to the model owner, not to security. Known false positives: services that merely renamed -- which is why the diff normalizes on endpoints rather than names, and a rename-only diff should produce zero findings. The quiet power: model decay becomes a monitored condition, converting "the model is stale" from a colleague complaint into an alert with an owner.

## Hunt-Next

Where threat modeling goes next, in yield order for my engagements. First: agentic AI architectures -- tool-calling pipelines, agent-to-agent boundaries, and model-to-production edges are new boundaries with no convention for what authenticates a crossing; the six questions apply unchanged and almost nobody has answers yet. Second: SBA cores maturing past first deployments -- the NRF any-to-any overlay is three years old in some networks, and the accumulated exceptions deserve a re-walk against the 33.501 text. Third: supply-chain boundaries as first-class crossings -- module registries, artifact stores, and CI federation edges the last decade of models treated as infrastructure. Fourth: cross-organization model exchange -- two partners diffing their shared boundary rows against each other, which would have caught the audience-claim removal in the trace above at the boundary's other end. Fifth: modeling the model process -- trigger coverage, diff normalization quality, and open-question closure rates as program telemetry. The boundaries keep multiplying; the six questions have not needed a seventh yet.

## Proof of concept

`v5-poc/threat-modeling-stride-notes-poc.py` validates the artifact the session should produce: a boundary register where every row names its crossing principal, lists its controls (the gradient), answers the six STRIDE questions, and carries a review trigger:

```python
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
```

On the four-row embedded register it passes two boundaries, fails the partner row and the CI row, and ends with the prediction line: 2 shallow gradients -- expect recurring endpoint findings there.

## The lab

`v5-lab/threat-modeling-stride-notes-lab.yml` runs the drill offline: model one real boundary of yours, put the row in the register, and re-run -- every FAIL is a boundary findings will keep growing from.

---

**Hasan Adibara** -- Pentest Team Lead (MTN Irancell), Red Team Operations, Web & Network Penetration Testing. PTES / OWASP / MITRE ATT&CK.

## The senior layer

### Where it breaks at scale
STRIDE-per-element workshops produce diagrams; the senior surface is *model maintenance under change* — a threat model is stale the day after the first epic ships, and the senior practice is anchoring the model to the change process: every architecture-decision record updates the boundary inventory, every new integration re-interrogates its trust edges. At scale the deliverable is a living boundary register plus the review trigger that keeps it true, not a workshop artifact.

### The advanced variant
Two disciplines past the categories: *the adversary-voiced interrogation* (for each boundary, ask what the three most economical attacks across it would look like in this estate's actual tech — the STRIDE letters organize the question; the answer must be estate-specific or it is filler), and *the telecom/legacy overlay* (interconnect boundaries, vendor management paths, and the signaling-plane trust that web-era models never enumerate — the telco estate's threat model has categories the standard method misses). The advanced artifact connects each modeled threat to the control, test, or acceptance decision that handles it — a threat model that ends at "identified" has failed halfway.

### The hand-off
The estate-specific attacks each threat names live in the sibling technical repos; the risk-acceptance decision format pairs with `risk-assessment-method-notes`; the control mapping connects to `nist-csf-mapping-playbook`; the testing of modeled boundaries is the whole of the methodology repos.
