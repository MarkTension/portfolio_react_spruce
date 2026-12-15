+++
title = "Microcosmos: evolving swimmers in a differentiable fluid"
slug = "microcosmos-differentiable-artificial-life"
date = "2026-08"
tags = ["artificial-life", "gpgpu"]
video = "swimmer_2.webm"
+++

# Microcosmos: evolving swimmers in a differentiable fluid

<div style="display: flex; gap: 0.5em; justify-content: center; flex-wrap: wrap;">
<video src="/images/worm_v0_001_fluid_web.webm" style="width: 45%; max-width: 230px; object-fit: cover;" autoplay muted loop playsInline></video>
<video src="/images/swimmer_2.webm" style="width: 45%; max-width: 230px; object-fit: cover;" autoplay muted loop playsInline></video>
</div>

We released Microcosmos, a GPU artificial life platform where creatures are elastic filaments swimming in a viscous fluid. It's work I did for the ALife Institute together with Ciaran Regan, Bert Wang-Chak Chan, Mizuki Oka, Kenneth O. Stanley and [Grisha Szep](https://gszep.com/en/). The real blogpost with interactive demo, and videos is on the Artificial Life Institute website:

[Read the full release post at the ALife Institute](https://alife.institute/en/blog/microcosmos-release/)

- Paper: [arxiv.org/abs/2607.02954](https://arxiv.org/abs/2607.02954v1)
- Code: [github.com/alife-institute/microcosmos](https://github.com/alife-institute/microcosmos)
- Supplementary videos: [alife.institute/microcosmos-supp](https://alife.institute/microcosmos-supp/)

Here's some personal context on it.

### The gap it tries to close

<img width= "70%" src="/images/microcosmos_abstractness.webp" alt="ld image">

In [my reflections on the ALife 2025 conference](/blog/alife-25-conference-reflections) I wrote that the field tends to split into two camps. On one side you have abstract rule-based systems: cellular automata, Lenia, Boids. They're cheap, they scale, and you can search enormous spaces of them. On the other side you have physically-grounded simulators that are honest about their mechanics but so expensive that running evolution on top of them is out of reach.

Microcosmos is an attempt at the middle. Real physics, but arranged so the compute stays linear.

### The process

The trick was going for methods with local rules while adhering to physics rules (conservation of momentum etc). Instead of buffer lookups, we write forces to the texture (stigmergy). It's the sort of tricks I explained in my earlier work [An Order of Magnitude more boids](/blog/order-of-magnitude-boids). The steric force used in Microcosmos is using this to avoid getting the exact collisions.

Also the same methods for the filaments themselves: local linked lists and bending rules. Which are inspired by earlier work: [The actin locomotion project with Grisha](/blog/cell-locomotion-through-actin-polymerization). There we made these long polymers, modeled as  monomers with variables pointing to the address of their direct neighbors.

The breakthrough was going for Cosserat rods for bending instead of standard [PBD positional bending rules](https://mmacklin.com/2017-EG-CourseNotes.pdf). Positions are less stable. Particles could get too close to another, which could yield huge errors between target angle and the current state. Especially wrt differentiability it yields much cleaner results.

### Why I care about this research

Two reasons, both of which have been on my mind for a couple of years.

First is scale. Most of what I find beautiful in artificial life only shows up when you're squeezing every inch of compute available. High resolution, huge scale. Then things start to look really organic and complex. 

The second is that it LOOKS alive. I've argued before that ALife research deserves to be [taken to its visual limit](/blog/alife-25-conference-reflections), that it would generate more interest into the field. There's an interactive WebGPU demo in the browser too, which is a nice example.

And honestly, while it looks cool imo, with the water flow and actual swimminng dynamics etc., I think we just showed the _tool_ and its capabilities. The next step is to share the algorithms we're developing that could result in the open-ended complexity that we see in nature.

[See the actual post](https://alife.institute/en/blog/microcosmos-release/) for more.
