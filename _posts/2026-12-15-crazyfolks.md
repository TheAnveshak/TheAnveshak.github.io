---
title: "Crazyfolks: Distributed Consensus Control on a Crazyflie Swarm"
date: 2026-12-15
permalink: /posts/2026/12/crazyfolks/
excerpt: "Four drones, no boss, one line of control law. Then real hardware, where they turned out to be about 0.8 seconds late."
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

Say you want four drones to fly as a square. The obvious way: one computer that knows everything and shouts coordinates at everyone. Works great until that computer has a bad day.

The other way: each drone only looks at a couple of neighbours, and the square is something that *happens* to them.

That was our project at [COLD'26](/posts/2026/12/cold26/). Team **Crazyfolks**: Himanshu Paudel (Tribhuvan University), Nityansh Pant (RGIPT), Payal Sharma (IISER Tirupati), Yash Dadheech (IISER Pune) and me, mentored by Prof. Anuj Tiwari of the DIRo Lab, with Asmita Chakraborty as our TA.

<div class="pair">
<img src="/images/crazyfolks/together.gif" alt="Four Crazyflies taking off together">
<img src="/images/crazyfolks/straggler.gif" alt="Three Crazyflies taking off before the fourth">
</div>

*Left: four drones leave. Right: three leave, one needs a moment to think about it.*

## One line of control

Give drone $$i$$ an offset $$h_i$$, its corner of the square. Then

$$u_i = k \sum_{j \in \mathcal{N}_i} \big[(p_j - p_i) - (h_j - h_i)\big]$$

In English: look at your neighbours, compare where they are with where they *should* be relative to you, move to fix it. Stack all four and the formation error obeys

$$\dot{e} = -kLe, \qquad L = D - A$$

where $$L$$ is the graph Laplacian. Chemical engineers have seen this: four stirred tanks trading with their neighbours until the concentrations even out. Consensus control is mixing with better marketing.

## The graph is the design

The error dies like $$e^{-k\lambda_2 t}$$, where $$\lambda_2$$ is the second smallest eigenvalue of $$L$$. So who talks to whom sets how fast you get a square.

![Formation error on six communication graphs](/images/crazyfolks/graphs.png)

*Same start, same gain, different friendships.*

A line has $$\lambda_2 = 0.59$$, a ring 2, everyone-talks-to-everyone 4. Close the line into a ring, which costs one link, and it converges about 3.4 times faster. The ring also stays connected if any one drone dies, with the fewest links that can manage that.

## Give it somewhere to go

The task was to carry a load from A to B. The load is a virtual leader $$p_0$$, and some drones can see it ($$b_i = 1$$):

$$u_i = k \sum_{j \in \mathcal{N}_i} \big[(p_j - p_i) - (h_j - h_i)\big] + k_0 b_i (p_0 + h_i - p_i) + \dot{p}_0$$

That last term is feedforward. Drop it and the swarm trails behind the whole way, like that one group-project member.

The catch: information is never instant. With a delay $$\tau$$, the formation stays stable only if $$k \lambda_{max} \tau < \pi/2$$. For our ring at $$\tau = 0.1$$ s that means $$k < 3.9$$. Crank the gain for speed and you eventually build a very expensive oscillator.

## Then we broke it

In simulation: a gust hits at 5 s, and at 9 s the drone that sees the leader dies.

[![Paths and errors with a gust and then a failure](/images/crazyfolks/gust_failure.png)](/images/crazyfolks/gust_failure.png)

The survivors re-form perfectly. But their centre stays about 4 cm off the leader, forever, because nobody left can see that error. Feedforward keeps them moving alongside, confidently and slightly wrong.

## Real drones

Hardware: Crazyflie 2.1 Brushless, Lighthouse positioning with 4 base stations, one Crazyradio, a fresh setpoint every 50 ms.

Now the fine print. In simulation (MuJoCo, full 6-DOF) the drones run the feedback law above. In the real flights they did **not**: we computed the paths first and streamed them. Shove a real drone and its neighbours would not have cared.

<div class="pair">
<img src="/images/crazyfolks/line_sim.gif" alt="Straight line carry in MuJoCo">
<img src="/images/crazyfolks/line_real.gif" alt="Straight line carry in the lab">
</div>

*Straight line: MuJoCo (left), the lab (right).*

<div class="pair">
<img src="/images/crazyfolks/eight_sim.gif" alt="Figure-8 in MuJoCo">
<img src="/images/crazyfolks/eight_real.gif" alt="Figure-8 in the lab">
</div>

*Figure-8, because straight lines are for people who don't want to impress anyone.*

| Real flight | Closest two drones got | Mean distance from plan | Worst |
|---|---|---|---|
| Straight line, 15 s | 0.54 m | 9 cm | 36 cm |
| Figure-8, 29 s | 0.89 m | 20 cm | 51 cm |

The minimum allowed gap was 0.25 m, so nobody kissed.

[![Flown and planned paths, figure-8](/images/crazyfolks/flown_vs_planned.png)](/images/crazyfolks/flown_vs_planned.png)

## The 0.8 second thing

Look at the paths: nearly on top of the plan. Look at the log: 20 cm off on average. Odd.

So slide the plan later in time and measure again. At a shift of 0.785 s the figure-8 error falls from 20.4 cm to 2.5 cm. The three straight-line flights agree, with best shifts between 0.74 and 0.79 s.

[![Tracking error against assumed lag](/images/crazyfolks/lag.png)](/images/crazyfolks/lag.png)

The drones weren't lost. They were fashionably late. My guess is the onboard controller forever chasing a setpoint that keeps moving, but it *is* a guess: we haven't separated it from radio, estimator or logging delay.

It matters for the obvious next step, closing the loop on hardware. If that lag behaved like a pure delay inside the consensus loop, the ring's limit would drop to about $$k < 0.5$$. We simulated with $$k = 1$$. So it is not just a matter of flipping a flag.

## Why a ChemE cares

A plant is also a bunch of things that mostly talk to their neighbours. My distributed MPC work asks who should talk to whom in a process. This asked the same question with propellers, and a much quicker way of finding out you're wrong.
