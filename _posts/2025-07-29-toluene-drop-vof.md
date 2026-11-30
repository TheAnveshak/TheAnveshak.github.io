---
title: "A Toluene Drop: Converged Is a Claim"
date: 2025-07-29
permalink: /posts/2025/07/toluene-drop-vof/
excerpt: A 2 mm toluene drop rising through water in a narrow tube, simulated with VOF in OpenFOAM on three meshes. The drop behaves; the mesh study does not.
tags:
  - cfd
  - multiphase-flow
  - openfoam
---

Liquid-liquid extraction columns are sized on drop rise velocity. It sets the residence time, the holdup and, through internal circulation, how fast solute crosses the interface. Khadamkar, Patwardhan and Mathpati (2017) simulated single toluene and n-butanol drops rising in confined water columns and showed how much a wall slows them down. I wanted to reproduce one of their cases on a laptop with open-source tools, and to see how far I could trust the number that came out.

Short answer: the drop behaves exactly as the physics says it should. The mesh study does not.

---

## 1. The Problem

A 2 mm toluene drop starts at rest, centred on the axis 5 mm above the floor of a water-filled tube. The tube diameter is twice the drop's, so \\(\lambda = d_p/D = 0.5\\). The tube is 100 mm tall (\\(50\,d_p\\)) and open at the top. Fluid properties are those of Khadamkar et al. (Table 3): \\(\rho_c = 997.02\\), \\(\rho_d = 862.3\\) kg/m³, \\(\mu_c = 0.8903\\), \\(\mu_d = 0.552\\) mPa s, \\(\sigma = 35\\) mN/m.

Both liquids are one fluid with a marker \\(\alpha\\) (1 in water, 0 in toluene), following Hirt and Nichols (1981):

$$\partial_t \alpha + \nabla\cdot(\alpha \mathbf{u}) + \nabla\cdot\big(\alpha(1-\alpha)\mathbf{u}_r\big) = 0,$$

$$\partial_t(\rho\mathbf{u}) + \nabla\cdot(\rho\mathbf{u}\mathbf{u}) = -\nabla p_{rgh} - (\mathbf{g}\cdot\mathbf{x})\nabla\rho + \nabla\cdot\big[\mu(\nabla\mathbf{u} + \nabla\mathbf{u}^T)\big] + \sigma\kappa\nabla\alpha,$$

with \\(\rho\\) and \\(\mu\\) weighted by \\(\alpha\\). The third term in the \\(\alpha\\) equation is an artificial compression flux that keeps the interface sharp (Klostermann et al., 2013). The last term in the momentum equation is surface tension as a body force (Brackbill et al., 1992).

The dimensionless groups decide most of the outcome before anything is computed:

| Group | Value | Consequence |
|---|---|---|
| \\(Eo = \Delta\rho g d_p^2/\sigma\\) | 0.15 | surface tension dominates: near-spherical drop |
| \\(Mo = g\mu_c^4\Delta\rho/(\rho_c^2\sigma^3)\\) | \\(1.95\times10^{-11}\\) | low-viscosity system |
| \\(\gamma = \mu_d/\mu_c\\) | 0.62 | mobile interface: internal circulation |
| \\(Re_t\\) (computed) | 160–190 | laminar, steady wake, straight-line rise |
| \\(We_t\\) (computed) | 0.29–0.40 | inertia cannot deform it either |

A drop this small rises straight, so the flow is axisymmetric. That allows a 2D wedge instead of Khadamkar's 3D domain, with one catch: the wedge makes the container a round tube, whereas theirs is a square duct of the same width. A planar 2D model, as in the Hysing et al. (2009) benchmark, would have been cheaper still. It would also have turned the drop into an infinite cylinder, and its rise velocity could never be compared with a sphere's.

---

## 2. Setup

OpenFOAM-9, `interFoam`. The numerical settings follow Klostermann et al. (Table I): `limitedLinearV 1` for momentum, `interfaceCompression vanLeer 1` for \\(\alpha\\), one \\(\alpha\\) corrector with two sub-cycles, PISO with three pressure correctors, and the momentum predictor on.

Two limits set the time step:

- **Convective (Hirt and Nichols):** the interface may not cross more than a fraction of a cell per step, so `maxCo 0.25`.
- **Capillary (Khadamkar eq. 15):** \\(\Delta t < \sqrt{(\rho_c+\rho_d)\Delta x^3/(4\pi\sigma)}\\), which is \\(2.3\times10^{-5}\\) s at 40 cells per diameter.

The capillary limit is the binding one by an order of magnitude: the Courant number never exceeded 0.03. So \\(\Delta t\\) was capped at roughly 0.43 of the capillary limit on every mesh.

| Mesh | Cells per \\(d_p\\) | Cells | \\(\Delta t_{max}\\) (s) | Wall time (4 cores) |
|---|---|---|---|---|
| M1 | 40 | 80,000 | \\(1.0\times10^{-5}\\) | 22 h for 1 s |
| M2 | 56 | 156,800 | \\(6.0\times10^{-6}\\) | 53 h for 1 s |
| M3 | 80 | 320,000 | \\(3.5\times10^{-6}\\) | 107 h for 0.65 s |

The meshes refine by a constant ratio of \\(\sqrt 2\\). The drop's terminal velocity is the \\(\alpha\\)-weighted volume average of \\(u_y\\) over the toluene, the same definition as the Hysing et al. benchmark.

---

## 3. Results

### 3.1 Rise velocity

![Rise velocity of the drop on three meshes](/images/drop_vt_history.png)

On every mesh the drop accelerates for about 0.2 s and then holds a constant velocity. That velocity is defined to within 0.03 mm/s once \\(t > 0.5\\) s. The plateau is real; its height is not settled:

| Mesh | \\(V_t\\) (mm/s) | \\(Re_t\\) | \\(C_D\\) | \\(t_{95}\\) (s) | Drop volume drift |
|---|---|---|---|---|---|
| M1 (40) | 84.2 | 189 | 0.50 | 0.20 | +0.12 % over 1 s |
| M2 (56) | 78.5 | 176 | 0.57 | 0.18 | +0.06 % over 1 s |
| M3 (80) | 71.1 | 159 | 0.70 | 0.16 | +0.004 % over 0.65 s |
| Clift wall factor, round tube | 71.0 | – | 0.70 | – | – |
| Khadamkar et al., 3D square duct, 40 CPD | 65.1 | 146 | 0.83 | – | – |

\\(V_t\\) is averaged over \\(0.5 \le t \le 0.6\\) s. At terminal velocity buoyancy balances drag, so \\(C_D = 4\Delta\rho g d_p/(3\rho_c V_t^2)\\). The Clift value is the unbounded velocity Khadamkar report (109.4 mm/s) multiplied by the round-tube wall factor \\((1-\lambda^2)^{3/2} = 0.65\\), which holds for \\(Re > 100\\) (Clift et al., 1978; Khadamkar eq. 5).

Mass is conserved to better than 0.2 % on every mesh, the property the VOF formulation was built for. The initial staircase sphere carries a volume error of +1.6 %, +0.4 % and −0.03 % on M1–M3. That shifts the diameter by at most 0.5 % and \\(V_t\\) by under 1 mm/s, an order of magnitude below the mesh trend.

### 3.2 Flow fields

<!-- FIGURE 3: velocity magnitude, M1 | M2 | M3, top row t = 0.1 s, bottom row t = 0.6 s -->
<!-- FIGURE 4: p_rgh, same layout -->
<!-- FIGURE 5: streamlines in the drop frame, t = 0.6 s, M1 | M2 | M3 -->

*[Figures 3–5 and their discussion go here once the ParaView frames are in.]*

### 3.3 Mesh study

![Terminal velocity against cell size](/images/drop_mesh_study.png)

This is the result that matters. Refining from 40 to 80 cells per diameter lowers \\(V_t\\) by 16 %, and the steps do not shrink: 5.8 mm/s from M1 to M2, then 7.4 mm/s from M2 to M3. A solution in its asymptotic range shows the opposite, with successive differences decreasing roughly as \\(r^{-p}\\).

The grid convergence index of Celik et al. (2008) makes this formal. The convergence ratio \\(R = \varepsilon_{21}/\varepsilon_{32} = 1.28\\) is greater than 1, which is the divergent case. Richardson extrapolation then returns an apparent order of 0.5 and an "extrapolated" velocity of 34 mm/s. That is not a result; it is the method telling you it does not apply.

For comparison, Khadamkar's own grid study moves only 3 % between 20 and 40 cells per diameter (67.2 → 65.1 mm/s).

**These three meshes do not establish mesh independence.** The M3 value landing on the Clift correlation (71.1 against 71.0) is, on present evidence, a coincidence: the trend has not stopped there.

---

## 4. Discussion

Three effects can make a coarse mesh rise too fast, and the runs so far cannot separate them:

1. **Boundary layer.** At \\(Re \approx 170\\), the outer boundary layer is about \\(d_p\,Re^{-1/2} \approx 0.15\\) mm thick: 3 cells at 40 CPD, 6 at 80. Too few cells across it underestimate the shear, and so the drag.
2. **Interface thickness.** Algebraic VOF spreads the interface over 3–4 cells (Klostermann et al.). On a coarse mesh that band is a larger fraction of the drop, and the density and viscosity jumps and the surface-tension force are spread with it. Khadamkar's coupled level-set/VOF with geometric reconstruction keeps the interface sharper. That is a plausible reason their grid study converges and this one does not.
3. **Time step.** \\(\Delta t\\) shrank with the mesh because the capillary limit scales as \\(\Delta x^{3/2}\\), so spatial and temporal error changed together. Both should be small at Courant numbers of 0.03, but "should be" is not a check.

The gap to Khadamkar (65.1 mm/s) has two sources, and they pull in opposite directions. Their duct is square: the corners add 27 % more flow area than a round tube of the same width, which should let their drop rise *faster* than mine. Their method also resolves the interface more sharply. The mesh trend suggests the second matters more.

What the runs do establish:

- the drop stays a sphere, rises in a straight line and reaches steady state by 0.2–0.3 s;
- mass is conserved to 0.1 %;
- confinement reduces the velocity by a factor of about 0.65 relative to the unbounded drop, close to the correlation.

What they do not establish is the terminal velocity to better than about 10 %.

---

## 5. What Would Settle It

- **A fourth mesh**, 113 cells per diameter (638,000 cells). If the step from M3 to it is smaller than 7.4 mm/s, the sequence is turning over and a Richardson estimate becomes meaningful.
- **Fixed \\(\Delta t\\)** on M1 and M2, set to M3's value, to separate temporal from spatial error.
- **A wide tube** (\\(\lambda \approx 0.1\\)) on the finest affordable mesh. That checks the drag law against the unbounded 109.4 mm/s with the wall taken out of the question.
- **Geometric interface reconstruction** (`PLIC`/`MPLIC` in OpenFOAM) on M1, the closest match to Khadamkar's method. If M1 then moves toward the M3 value, it is the interface, not the boundary layer.

Until then, the honest number is \\(V_t \le 71\\) mm/s, still falling.

---

**References**

- Brackbill, J. U., Kothe, D. B. and Zemach, C. (1992). A continuum method for modeling surface tension. *J. Comput. Phys.* 100, 335–354.
- Celik, I. B. et al. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *J. Fluids Eng.* 130, 078001.
- Clift, R., Grace, J. R. and Weber, M. E. (1978). *Bubbles, Drops, and Particles.* Academic Press.
- Hirt, C. W. and Nichols, B. D. (1981). Volume of fluid (VOF) method for the dynamics of free boundaries. *J. Comput. Phys.* 39, 201–225.
- Hysing, S. et al. (2009). Quantitative benchmark computations of two-dimensional bubble dynamics. *Int. J. Numer. Meth. Fluids* 60, 1259–1288.
- Khadamkar, H. P., Patwardhan, A. W. and Mathpati, C. S. (2017). Computational fluid dynamics simulations of single drops in confined geometries. *Ind. Eng. Chem. Res.* 56, 8311–8329.
- Klostermann, J., Schaake, K. and Schwarze, R. (2013). Numerical simulation of a single rising bubble by VOF with surface compression. *Int. J. Numer. Meth. Fluids* 71, 960–982.
