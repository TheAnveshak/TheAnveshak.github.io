---
title: "A Toluene Drop"
date: 2025-07-29
permalink: /posts/2025/07/toluene-drop-vof/
excerpt: A 2 mm toluene drop rising through water in a narrow tube, simulated with VOF in OpenFOAM on three meshes. The drop behaves; the mesh study does not.
tags:
  - cfd
  - multiphase-flow
  - openfoam
---

Liquid-liquid extraction columns are sized on drop rise velocity. It sets the residence time, the holdup and, through internal circulation, how fast solute crosses the interface. Khadamkar, Patwardhan and Mathpati (2017) simulated single toluene and n-butanol drops rising in confined water columns and showed how much a wall slows them down. I wanted to reproduce one of their cases on a laptop with open-source tools, as a part of my internship.

---

## 1. The Problem

A 2 mm toluene drop starts at rest, centred on the axis 5 mm above the floor of a water-filled tube. The tube diameter is twice the drop's, so \\(\lambda = d_p/D = 0.5\\). The tube is 100 mm tall (\\(50\,d_p\\)) and open at the top. Fluid properties are those of Khadamkar et al. (Table 3): \\(\rho_c = 997.02\\), \\(\rho_d = 862.3\\) kg/m³, \\(\mu_c = 0.8903\\), \\(\mu_d = 0.552\\) mPa s, \\(\sigma = 35\\) mN/m.

Both liquids are one fluid with a marker \\(\alpha\\) (1 in water, 0 in toluene), following Hirt and Nichols (1981):

$$\partial_t \alpha + \nabla\cdot(\alpha \mathbf{u}) + \nabla\cdot\big(\alpha(1-\alpha)\mathbf{u}_r\big) = 0,$$

$$\partial_t(\rho\mathbf{u}) + \nabla\cdot(\rho\mathbf{u}\mathbf{u}) = -\nabla p_{rgh} - (\mathbf{g}\cdot\mathbf{x})\nabla\rho + \nabla\cdot\big[\mu(\nabla\mathbf{u} + \nabla\mathbf{u}^T)\big] + \sigma\kappa\nabla\alpha,$$

with \\(\rho\\) and \\(\mu\\) weighted by \\(\alpha\\). The third term in the \\(\alpha\\) equation is an artificial compression flux that keeps the interface sharp (Klostermann et al., 2013). The last term in the momentum equation is surface tension as a body force (Brackbill et al., 1992).

| Group | Value | Consequence |
|---|---|---|
| \\(Eo = \Delta\rho g d_p^2/\sigma\\) | 0.15 | surface tension dominates: near-spherical drop |
| \\(Mo = g\mu_c^4\Delta\rho/(\rho_c^2\sigma^3)\\) | \\(1.95\times10^{-11}\\) | low-viscosity system |
| \\(\gamma = \mu_d/\mu_c\\) | 0.62 | mobile interface: internal circulation |
| \\(Re_t\\) (computed) | 160–190 | laminar, steady wake, straight-line rise |
| \\(We_t\\) (computed) | 0.29–0.40 | inertia cannot deform it either |

A drop this small rises straight, so the flow is axisymmetric. That allows a 2D wedge instead of Khadamkar's 3D domain, with one catch: the wedge makes the container a round tube, whereas theirs is a square duct of the same width. A planar 2D model, as in the Hysing et al. (2009) benchmark, would have been cheaper still.

---

## 2. Setup

OpenFOAM-9 (`interFoam`) on Kubuntu 24.04.5 LTS, on a laptop with an Intel Core i5-10300H (4 cores, 8 threads) and 32 GB RAM. Runs were parallel with Open MPI: 4 processes, one per physical core, with the domain split by Scotch decomposition.

Discretisation follows Klostermann et al. (Table I):

| Term | Scheme | Order |
|---|---|---|
| \\(\partial_t\\) | Euler implicit | 1 |
| Gradients | Gauss linear | 2 |
| \\(\nabla\cdot(\rho\mathbf{u}\mathbf{u})\\) | `limitedLinearV 1` | 2, 1 near steep gradients |
| \\(\nabla\cdot(\alpha\mathbf{u})\\) | `vanLeer` | 2, 1 at the interface |
| \\(\nabla\cdot(\alpha(1-\alpha)\mathbf{u}_r)\\) | `interfaceCompression`, \\(c_\alpha = 1\\) | – |
| Viscous terms, Laplacians | Gauss linear corrected | 2 |

Both convection schemes are TVD. The face value is a blend of a second-order interpolation and first-order upwind, weighted by a limiter \\(\psi(r)\\), where \\(r\\) is the ratio of consecutive gradients. In smooth regions \\(\psi = 1\\) and the scheme is second order. Near a jump \\(\psi \to 0\\) and it reverts to upwind, which prevents over- and undershoots at the cost of local numerical diffusion. `limitedLinearV 1` uses \\(\psi = \max[0, \min(2r, 1)]\\), with one limiter for all velocity components, taken along the direction of steepest change. `vanLeer` uses \\(\psi = (r+|r|)/(1+|r|)\\) and is the usual choice for a bounded scalar such as \\(\alpha\\).

TVD advection alone smears \\(\alpha\\) over time. The compression term adds a flux normal to the interface, of speed \\(c_\alpha\vert\mathbf{u}\vert\\), which acts only where \\(0 < \alpha < 1\\). The MULES limiter keeps \\(\alpha\\) in \\([0, 1]\\). Euler time stepping is first order but bounded, and its error is small here because \\(\Delta t\\) is set by the capillary limit, well below the convective one.

Each time step solves \\(\alpha\\) (one corrector, two sub-cycles, semi-implicit MULES), updates \\(\rho\\) and \\(\mu\\), solves momentum once and corrects pressure three times (PISO).

| Equation | Solver | Tolerance |
|---|---|---|
| \\(p_{rgh}\\) | GAMG, DIC smoother | \\(10^{-7}\\), relTol 0.01 (0 on the final corrector) |
| \\(\mathbf{u}\\) | smoothSolver, symmetric Gauss–Seidel | \\(10^{-7}\\) |
| \\(\alpha\\) | smoothSolver, symmetric Gauss–Seidel | \\(10^{-8}\\) |

The pressure equation is elliptic and has a density jump at the interface, so it gets multigrid. The momentum and \\(\alpha\\) equations are diagonally dominant at these time steps and converge in one or two sweeps.

Two limits set the time step:

- **Convective (Hirt and Nichols):** the interface may not cross more than a fraction of a cell per step, so `maxCo 0.25`.
- **Capillary (Khadamkar eq. 15):** \\(\Delta t < \sqrt{(\rho_c+\rho_d)\Delta x^3/(4\pi\sigma)}\\), which is \\(2.3\times10^{-5}\\) s at 40 cells per diameter.

The capillary limit is the binding one; the Courant number stayed below 0.03. \\(\Delta t\\) was capped at about 0.43 of the capillary limit on every mesh.

| Mesh | Cells per \\(d_p\\) | Cells | \\(\Delta t_{max}\\) (s) | Wall time (4 cores) |
|---|---|---|---|---|
| M1 | 40 | 80,000 | \\(1.0\times10^{-5}\\) | 22 h for 1 s |
| M2 | 56 | 156,800 | \\(6.0\times10^{-6}\\) | 53 h for 1 s |
| M3 | 80 | 320,000 | \\(3.5\times10^{-6}\\) | 107 h for 0.65 s |

The meshes refine by a constant ratio of \\(\sqrt 2\\). The terminal velocity is the \\(\alpha\\)-weighted volume average of \\(u_y\\) over the toluene, as in the Hysing et al. benchmark.

---

## 3. Results

### 3.1 Rise velocity

![Rise velocity of the drop on three meshes](/images/drop_vt_history.png)

On every mesh the drop accelerates for about 0.2 s and then rises at constant velocity, steady to within 0.03 mm/s after \\(t = 0.5\\) s.

| Mesh | \\(V_t\\) (mm/s) | \\(Re_t\\) | \\(C_D\\) | \\(t_{95}\\) (s) | Drop volume drift |
|---|---|---|---|---|---|
| M1 (40) | 84.2 | 189 | 0.50 | 0.20 | +0.12 % over 1 s |
| M2 (56) | 78.5 | 176 | 0.57 | 0.18 | +0.06 % over 1 s |
| M3 (80) | 71.1 | 159 | 0.70 | 0.16 | +0.004 % over 0.65 s |
| Clift wall factor, round tube | 71.0 | – | 0.70 | – | – |
| Khadamkar et al., 3D square duct, 40 CPD | 65.1 | 146 | 0.83 | – | – |

\\(V_t\\) is averaged over \\(0.5 \le t \le 0.6\\) s. At terminal velocity buoyancy balances drag, so \\(C_D = 4\Delta\rho g d_p/(3\rho_c V_t^2)\\). The Clift value is Khadamkar's unbounded velocity (109.4 mm/s) times the round-tube wall factor \\((1-\lambda^2)^{3/2} = 0.65\\), valid for \\(Re > 100\\) (Clift et al., 1978; Khadamkar eq. 5).

Drop volume is conserved to within 0.12 % on every mesh. The initial staircase sphere has a volume error of +1.6 %, +0.4 % and −0.03 % on M1–M3. This changes the diameter by at most 0.5 % and \\(V_t\\) by less than 1 mm/s.

### 3.2 Flow fields

![Velocity magnitude around the drop on M1, M2 and M3, at t = 0.1 s (top) and t = 0.6 s (bottom)](/images/drop_U.png)

*Figure 3. Velocity magnitude, lab frame, 0–0.2 m/s on every panel. Columns M1 | M2 | M3, rows t = 0.1 and 0.6 s. Black line: \\(\alpha = 0.5\\). Each frame is centred on the drop, 3 mm below to 5 mm above, wall to wall.*

*[Discussion of Figure 3.]*

![Pressure p_rgh around the drop on M1, M2 and M3, at t = 0.1 s (top) and t = 0.6 s (bottom)](/images/drop_prgh.png)

*Figure 4. \\(p_{rgh}\\), −60 to 10 Pa on every panel, same layout as Figure 3.*

*[Discussion of Figure 4.]*

![Streamlines in the drop frame on M1, M2 and M3 at t = 0.6 s](/images/drop_streamlines.png)

*Figure 5. Streamlines of \\(\mathbf{u} - V_t\,\hat{\mathbf{j}}\\) at t = 0.6 s, with \\(V_t\\) = 84.2, 78.5 and 71.1 mm/s on M1–M3. Seeded on a line across the drop centre.*

*[Discussion of Figure 5: internal circulation and wake.]*

### 3.3 Mesh study

![Terminal velocity against cell size](/images/drop_mesh_study.png)

Refining from 40 to 80 cells per diameter lowers \\(V_t\\) by 16 %. The differences grow with refinement: 5.8 mm/s from M1 to M2, 7.4 mm/s from M2 to M3. In the asymptotic range they would decrease.

By the grid convergence index procedure of Celik et al. (2008), the convergence ratio \\(R = \varepsilon_{21}/\varepsilon_{32} = 1.28\\) is greater than 1, which is the divergent case. Richardson extrapolation is not valid here; it gives an apparent order of 0.5 and an extrapolated velocity of 34 mm/s.

Khadamkar's grid study changes by 3 % between 20 and 40 cells per diameter (67.2 → 65.1 mm/s).

These three meshes do not establish mesh independence. The agreement of M3 with the Clift correlation (71.1 against 71.0) cannot be taken as convergence while the trend continues.

---

## 4. Discussion

Three effects can make a coarse mesh rise too fast. The present runs do not separate them.

1. **Boundary layer.** At \\(Re \approx 170\\) the outer boundary layer is about \\(d_p\,Re^{-1/2} \approx 0.15\\) mm thick: 3 cells at 40 CPD, 6 at 80. Under-resolving it underestimates the shear stress and the drag.
2. **Interface thickness.** Algebraic VOF spreads the interface over 3–4 cells (Klostermann et al.). On a coarse mesh this band is a larger fraction of the drop, and the density and viscosity jumps and the surface-tension force are spread with it. Khadamkar used coupled level-set/VOF with geometric reconstruction, which keeps the interface sharper. This may be why their grid study converges and this one does not.
3. **Time step.** \\(\Delta t\\) decreased with the mesh because the capillary limit scales as \\(\Delta x^{3/2}\\), so spatial and temporal errors changed together. The temporal error is expected to be small at Courant numbers below 0.03, but this was not tested.

The difference from Khadamkar (65.1 mm/s) has two sources acting in opposite directions. A square duct has 27 % more flow area than a round tube of the same width, which would make their drop rise faster. Their interface method is sharper, which the mesh trend suggests lowers \\(V_t\\). The second appears to dominate.

The runs establish that the drop stays spherical, rises in a straight line, reaches steady state by 0.2–0.3 s and conserves volume to 0.12 %. Confinement reduces the velocity to about 0.65 of the unbounded value, close to the correlation. The terminal velocity itself is not established to better than about 10 %.

---

## 5. Further Work

- A fourth mesh, 113 cells per diameter (638,000 cells). If the M3 to M4 difference is below 7.4 mm/s, Richardson extrapolation becomes applicable.
- Fixed \\(\Delta t\\) on M1 and M2, equal to M3's, to separate temporal from spatial error.
- A wide tube (\\(\lambda \approx 0.1\\)) on the finest affordable mesh, to compare with the unbounded 109.4 mm/s without wall effects.
- Geometric interface reconstruction (`PLIC`/`MPLIC` in OpenFOAM) on M1, the closest match to Khadamkar's method. If M1 then moves toward M3, the interface treatment is the main error.

On present results, \\(V_t \le 71\\) mm/s.

---

**References**

- Brackbill, J. U., Kothe, D. B. and Zemach, C. (1992). A continuum method for modeling surface tension. *J. Comput. Phys.* 100, 335–354.
- Celik, I. B. et al. (2008). Procedure for estimation and reporting of uncertainty due to discretization in CFD applications. *J. Fluids Eng.* 130, 078001.
- Clift, R., Grace, J. R. and Weber, M. E. (1978). *Bubbles, Drops, and Particles.* Academic Press.
- Hirt, C. W. and Nichols, B. D. (1981). Volume of fluid (VOF) method for the dynamics of free boundaries. *J. Comput. Phys.* 39, 201–225.
- Hysing, S. et al. (2009). Quantitative benchmark computations of two-dimensional bubble dynamics. *Int. J. Numer. Meth. Fluids* 60, 1259–1288.
- Khadamkar, H. P., Patwardhan, A. W. and Mathpati, C. S. (2017). Computational fluid dynamics simulations of single drops in confined geometries. *Ind. Eng. Chem. Res.* 56, 8311–8329.
- Klostermann, J., Schaake, K. and Schwarze, R. (2013). Numerical simulation of a single rising bubble by VOF with surface compression. *Int. J. Numer. Meth. Fluids* 71, 960–982.
