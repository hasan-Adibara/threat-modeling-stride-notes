# Threat modeling with STRIDE: interrogate boundaries, not categories

Threat modeling is the cheapest hour in an engagement and the one most teams skip. A scan tells you what is broken today; a model tells you where the architecture will keep producing breakage no matter how many findings you fix. These notes describe the STRIDE workflow I run before touching a web estate or a telecom core segment, tuned by what has actually produced findings rather than by what looks rigorous in a slide deck.

## Where threat modeling actually fails

The common failure is the modeling session that becomes an architecture review. Eight engineers, two hours, one whiteboard, and the output is a beautiful diagram of the system as the lead architect wishes it existed. The security analysis never starts because the group ran out of time arguing about queue names. I now timebox ruthlessly: sixty to ninety minutes per system, one facilitator who owns the marker, and a hard rule that disagreements about how the system works get logged as open questions rather than resolved in the room.

The opposite failure is the model nobody uses afterward -- forty threats in a spreadsheet, none of which appear in any test plan, backlog, or risk register. A threat without an owner and a verification method is decoration. My rule is that the session is not finished until every threat is mapped to a test case in the pentest plan, a ticket in the engineering backlog, or an explicit acceptance by a named risk owner with a review date.

The third failure is modeling at the wrong altitude: one diagram for a 5G core with hundreds of network functions is unreadable, one for a three-tier web app is trivial. I model at two levels -- a context diagram showing boundaries with the outside world that leadership can read, and a container diagram showing internal boundaries that the test team works from. The 3GPP TS 23.501 architecture figures are a decent starting skeleton for telecom work; most of the interesting threats live at the edges those figures draw.

## STRIDE as a boundary interrogation technique

STRIDE works when you stop treating it as six categories to brainstorm and start treating it as a checklist interrogating each boundary in turn. For every crossing, I ask the six questions mechanically: what does spoofing look like here, what can be tampered with in transit or at rest, what repudiation is possible if either side lies, what is disclosed if this channel or store leaks, what happens if this service is denied, and what does elevation of privilege mean given who is on each side. Applied to a telecom core, the N2 (gNB to AMF, NGAP over SCTP) and N4 (SMF to UPF, PFCP) questions alone surface findings that scans never will: an SBA interface (NRF-registered HTTP/2 services on the 5G service-based architecture) trusting network-layer isolation as its only authentication is a spoofing and elevation finding waiting for one misconfigured route. Applied to a web estate, the edge between the session store and the application decides whether repudiation is even meaningful.

STRIDE's value is not the taxonomy, it is the completeness guarantee. Human brainstorming finds the threats the room finds interesting; a mechanical per-boundary walk finds the boring ones, and the boring ones are where incidents actually happen.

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

The row with a gap in the last two columns is the pentest plan. When I run the pentest that follows, my test plan is derived directly from that inventory, and the findings map back to boundaries, which changes how clients consume them. A finding stated as "the ID token is accepted from any issuer" is a patch request; the same finding stated as "the boundary between the partner IdP and the account service authenticates the issuer, not the audience" is an architecture decision. Boundaries outlive patches: if a boundary has no authentication answer at all, fixing one endpoint on it produces a whack-a-mole pattern the client will be paying for indefinitely -- and the model is what proves that pattern before you spend a year demonstrating it one endpoint at a time.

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

## What stale models leave observable

The detection angle for threat modeling is meta but real. The model's own artifacts generate telemetry about the organization's blind spots, and none of it requires a sensor you do not already have:

| Signal | Artifact / telemetry | Meaning | Noise |
|---|---|---|---|
| Deployed service absent from model | CMDB vs diagram diff | unexamined boundary in production | low |
| Boundary row with no auth answer | the inventory table itself | standing design gap | near zero |
| Model older than latest major change | document date vs release history | decayed map | low |
| Threats with no ticket or owner | tracker cross-reference | decoration, not program | near zero |
| Finding class recurring on one boundary | pentest findings by boundary | patch-level fixes on a design gap | low |

A story that explains why I trust the diff more than the diagram: on one assessment, the client's threat model was genuinely good -- three years old. In those three years they had added a partner federation, moved two services into a cloud tenancy, and replaced their SSO vendor. None of the three appeared in the model, and all three held the engagement's most serious findings, each on a boundary whose authentication answer was "the way it used to work". The model was accurate for an architecture that no longer existed, which is more dangerous than no model, because it reads as coverage. Since then I open every threat-modeling engagement by diffing the diagram against the CMDB, and the diff is usually the best hour of the assessment.

Threat modeling, done this way, is not documentation -- it is the cheapest form of penetration testing that exists, because every boundary question you answer in the room is an exploit you will never have to write. I would rather interrogate a diagram for ninety minutes than discover the missing authentication answer at packet speed.

---

**Hasan Adibara** -- Pentest Team Lead (MTN Irancell), Red Team Operations, Web & Network Penetration Testing. PTES / OWASP / MITRE ATT&CK.
