---
title: "Crazyfolks: Distributed Consensus Control on a Crazyflie Swarm"
date: 2026-12-15
permalink: /posts/2026/12/crazyfolks/
excerpt: "Our COLD'26 project on distributed consensus control for four Crazyflie drones, in simulation and on real hardware."
tags:
  - control
  - multi-agent-systems
  - drones
  - graph-theory
comments: true
---

<style>
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem;margin:1.2rem 0 .3rem}
.pair img{width:100%;display:block;border-radius:4px}
</style>

Say you want four drones to fly as a square. The obvious way is to have one computer that knows everything and sends every drone its coordinates, which works as long as that computer and its link keep working.

The distributed way is to let each drone look only at a couple of neighbours, so that the square emerges from these local corrections.

That was our project at [COLD'26](/posts/2026/12/cold26/). Team **Crazyfolks**: Himanshu Paudel (Tribhuvan University), Nityansh Pant (RGIPT), Payal Sharma (IISER Tirupati), Yash Dadheech (IISER Pune) and me, mentored by Prof. Anuj Tiwari of the DIRo Lab, with Asmita Chakraborty as our TA.

<div class="pair">
<img src="/images/crazyfolks/together.gif" alt="Four Crazyflies taking off together">
<img src="/images/crazyfolks/straggler.gif" alt="Three Crazyflies taking off before the fourth">
</div>

*Left: all four drones take off together. Right: one of them lifts off a little after the other three.*

## One line of control

Give drone $$i$$ an offset $$h_i$$, its corner of the square. Then

$$u_i = k \sum_{j \in \mathcal{N}_i} \big[(p_j - p_i) - (h_j - h_i)\big]$$

In words, each drone compares where its neighbours are with where they *should* be relative to it, and moves to correct the difference. Stacking all four, the formation error obeys

$$\dot{e} = -kLe, \qquad L = D - A$$

where $$L$$ is the graph Laplacian. This will look familiar to chemical engineers, since it has the same form as stirred tanks exchanging with their neighbours until the concentrations even out.

## The graph is the design

The error dies like $$e^{-k\lambda_2 t}$$, where $$\lambda_2$$ is the second smallest eigenvalue of $$L$$. The choice of who talks to whom therefore sets how quickly the square forms.

![Formation error on six communication graphs](/images/crazyfolks/graphs.png)

*Formation error on six communication graphs, with the same start and gain.*

A line graph has $$\lambda_2 = 0.59$$, a ring has 2 and the complete graph has 4. Closing the line into a ring costs one extra link and makes it converge about 3.4 times faster. The ring also stays connected if any one drone fails, and no graph with fewer links can do that.

## Give it somewhere to go

The task was to carry a load from A to B. The load is a virtual leader $$p_0$$, and some drones can see it ($$b_i = 1$$):

$$u_i = k \sum_{j \in \mathcal{N}_i} \big[(p_j - p_i) - (h_j - h_i)\big] + k_0 b_i (p_0 + h_i - p_i) + \dot{p}_0$$

The last term is feedforward, and without it the swarm trails behind the leader for the whole journey.

Information is never instantaneous, though. With a delay $$\tau$$, the formation stays stable only if $$k \lambda_{max} \tau < \pi/2$$. For our ring at $$\tau = 0.1$$ s that means $$k < 3.9$$. Raising the gain to converge faster will eventually make the swarm oscillate and go unstable.

## Gusts and failures

In simulation, we hit the swarm with a gust at 5 s and then failed the drone that could see the leader at 9 s.

[![Paths and errors with a gust and then a failure](/images/crazyfolks/gust_failure.png)](/images/crazyfolks/gust_failure.png)

The remaining drones recover their shape, but their centre stays about 4 cm away from the leader because none of them can measure that offset. Feedforward keeps them moving parallel to the leader without ever closing the gap.

## Real drones

Hardware: Crazyflie 2.1 Brushless, Lighthouse positioning with 4 base stations, one Crazyradio, a fresh setpoint every 50 ms.

In simulation (MuJoCo, full 6-DOF) the drones run the feedback law above. In the real flights they did **not**: we computed the paths first and streamed them. This means that if a real drone had been pushed, its neighbours would not have reacted.

<div class="pair">
<img src="/images/crazyfolks/line_sim.gif" alt="Straight line carry in MuJoCo">
<img src="/images/crazyfolks/line_real.gif" alt="Straight line carry in the lab">
</div>

*Straight line: MuJoCo (left), the lab (right).*

<div class="pair">
<img src="/images/crazyfolks/eight_sim.gif" alt="Figure-8 in MuJoCo">
<img src="/images/crazyfolks/eight_real.gif" alt="Figure-8 in the lab">
</div>

*Figure-8: MuJoCo (left), the lab (right).*

| Real flight | Closest two drones got | Mean distance from plan | Worst |
|---|---|---|---|
| Straight line, 15 s | 0.54 m | 9 cm | 36 cm |
| Figure-8, 29 s | 0.89 m | 20 cm | 51 cm |

The minimum allowed gap was 0.25 m, and every flight stayed well above it.

[![Flown and planned paths, figure-8](/images/crazyfolks/flown_vs_planned.png)](/images/crazyfolks/flown_vs_planned.png)

## Tracking lag

The flown paths lie almost on top of the planned ones, yet the logs show the drones 20 cm from plan on average in the figure-8.

Timing explains most of this, because if the plan is shifted later in time and the error measured again, then at a shift of 0.785 s the figure-8 error falls from 20.4 cm to 2.5 cm. The three straight-line flights agree, with best shifts between 0.74 and 0.79 s.

[![Tracking error against assumed lag](/images/crazyfolks/lag.png)](/images/crazyfolks/lag.png)

So most of the error was the drones following the right path late. A likely cause is the onboard controller chasing a setpoint that keeps moving, although this has not been separated from radio, estimator or logging delay.

It matters for the obvious next step, closing the loop on hardware. If that lag behaved like a pure delay inside the consensus loop, the ring's limit would drop to about $$k < 0.5$$. We simulated with $$k = 1$$. Closing the loop on hardware would therefore need the lag to be measured and accounted for first.
