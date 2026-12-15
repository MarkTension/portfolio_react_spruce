+++
title = "Diffusion modeling analogy for human-machine collaboration"
draft = true
tags = []
+++

# Diffusion modeling analogy for human-machine collaboration

<div style="display: flex; gap: 0.5em; justify-content: center; flex-wrap: wrap;">
<video src="/images/worm_v0_001_fluid_web.webm" style="width: 45%; max-width: 230px; object-fit: cover;" autoplay muted loop playsInline></video>
<video src="/images/swimmer_2.webm" style="width: 45%; max-width: 230px; object-fit: cover;" autoplay muted loop playsInline></video>
</div>

Here's a way of thinking I find useful in thinking about how and where humans and AI collaborate. 

The analogy is as follows. 
Diffusion models are a way to approximate a really deep network, by taking a slightly smaller network, and let it iterate over its input. 

In the first iterations it approximates the coarse steps, the low-frequency matter, and while each step increases the signal to noise ratio, the model allows itself to work on progressively finer details, the higher frequency information.

This low-frequency and high-frequency information is especially easy to see in the domain I've been applying these models to, Locomotion. Where frequency is what defines movement: The low-frequency information comprises (where in the stride the pose is), and stance (squatted, or upright, etc).





Seems like human tech history is always offloading more high frequencies stuff to machines / tools, and we do the lower and lower frequencies