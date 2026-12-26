# Is our inertia-scaled arm damping novel? (literature check, Nov 28 2026)

## What we claim

**Damping rule.** Each arm servo, on the shoulder, elbow and wrist, gets

    D_j = max(D_j0, 2 ζ sqrt(K_j I_j(q, m̂)))

- `I_j` is the joint inertia from the controller's model.
- It includes the servo armature and the payload mass measured in flight by the arm's own joint torques.

**Stability analysis** (`Code/paper/stability.py`):
- Each joint is treated as a decoupled PD servo with a 2nd-order velocity filter.
- Routh-Hurwitz then gives a stable region in (ζ, ω_f/ω_n).
- Armature raises `I`, which lowers ω_n. This widens the range of damping ratios a joint can take. That is why damping the soft arm only became possible once the armature was modelled.

## What the literature already has

1. **The formula is the textbook design.** `D = 2ζ sqrt(K I)` is critical-damping design for a second-order joint.
   - Damping designed from the configuration-dependent inertia is standard in impedance control. The usual method diagonalises the inertia and stiffness matrices together ("double diagonalisation"), then designs each mode with a chosen ζ.
   - Our rule is the decoupled special case, using the diagonal of the joint-space inertia.
   - Sources:
     - [Coleman, Franzese, Borja, damping design for manipulators](https://repository.tudelft.nl/file/File_ea811dcb-42bb-485d-8e50-f3856d11c62f)
     - [arXiv 2604.20557](https://arxiv.org/pdf/2604.20557)
     - [arXiv 2611.10778](https://arxiv.org/pdf/2611.10778)
     - [arXiv 2506.10239](https://arxiv.org/pdf/2506.10239)
2. **Payload-adaptive and impedance control for aerial manipulators exists.**
   - Adaptive impedance with stability proofs, without a model of the vehicle-arm coupling: [arXiv 2504.01983](https://arxiv.org/html/2504.01983v1).
   - Online estimation of payload parameters in passivity-based aerial-manipulator control: [PMC7309101](https://pmc.ncbi.nlm.nih.gov/articles/PMC7309101).
   - Swing damping for cable-suspended loads without payload parameters: [arXiv 2608.18625](https://arxiv.org/pdf/2608.18625).
3. **Our stability argument is classical.**
   - A filtered derivative limits the damping a PD loop can take.
   - Reflected inertia (gear ratio squared) behaves like a change in servo gain.
   - Sampling can destabilise a PD loop.
   - Writing out the 4th-order characteristic polynomial and applying Routh-Hurwitz is a standard exercise. I found no paper with our exact bound, but it is not a new method.
   - Sources:
     - [UW lecture on PD and Routh](https://faculty.washington.edu/chx/teaching/fbintro/lec11-pd-control-unstable-system/)
     - [Machine Design, inertia acts like a servo gain](https://www.machinedesign.com/automation-iiot/article/21826253/course-audit-motion-control-made-easy)
     - [JSME 1997, sample-and-hold](https://www.jstage.jst.go.jp/article/jsmec1993/40/1/40_1_65/_article/-char/en)

## What could still be ours (narrow, and to be shown by evidence)

- **The combination on a soft-servo aerial manipulator carrying unknown parcels.** Damping is sized from a payload mass weighed in flight by the same arm's joint torques, and the servo armature is modelled. I found no paper doing exactly this, but this was a first search, not a systematic review.
- **The empirical finding.** The same rule helps every flight controller underneath it. The damping factorial (`damping_factorial_protocol.md`) tests exactly that. If the benefit is large and consistent across controllers, transferability is the defensible contribution. If it is not, the damping is an implementation detail.

## Wording for the report

- **Avoid:** "a novel damping law" or "a new stability analysis".
- **Use:** "we apply critical-damping design with payload-aware inertia, using the arm's own in-flight weighing, and show how much it adds to each of six flight controllers".
<!-- Cups_Y1106 -->
