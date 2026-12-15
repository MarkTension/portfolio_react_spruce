+++
title = "Locomotion by Actin Polymerization"
slug = "cell-locomotion-through-actin-polymerization"
date = "2026-05"
tags = ["webgpu", "programming", "generative-art"]
img = "actin_header.png"
video = "video_polymerition.webm"
+++

# Emergent 2D Cell Locomotion with Actin Polymerization

<video width="90%" src="/images/video_polymerition.webm" autoplay muted loop playsInline></video>

## Preface
This project was done together by [Grisha Szep](https://gszep.com/en/) and me in 2025, from spring to autumn.
Our goal was to work together, and create an interesting looking interactive simulation of emergent cell locomotion with WebGPU.
Grisha has a background in physics and a PhD in computational biology, and both of us love artistic projects.
Looking back, the way we handled self-assembly via texture writing feels like the heart of the project. It wasn't the most obvious approach, but it ended up being the most rewarding puzzle to solve. 

Beyond the code, it was great to tackle this together. Working with Grisha taught me things about the intersection of biology and physics that I never would have picked up on my own.

Without further ado, here is a preview of the result:

<iframe width="560" height="315" src="https://www.youtube.com/embed/A6UFy-r9Qu0" title="YouTube video player" frameborder="0" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>


# Background
## Bringing biology to life
Learning about complex bio-chemical pathways when I was a neurobiology student was fascinating. I remember being even more fascinated about imaging how things would _look_ when all clicked together as a working machine: All the colorful proteins clicking together and flowing through the crazy machinery of nature.

## Single-cell locomotion
We chose to focus on cell locomotion. Specifically cell locomotion based on actin polymerization, as seen in eukaryotic cells, like the zebrafish’s.

The mechanism is as follows:
Actin proteins are floating around the cellular fluid (cytoplasma). They’re refered to as monomers. They can self-assemble: binding to eachother (polymerize) to form longer actin polymers. The actin particle can unbind from the polymer as well. Polymerization and depolymerization are triggered by actin-binding proteins.

What allows this process functionality is that binding can only happen at one end of the chain (the + end) and depolymerization at the other (-) end. This mechanism is called threadmilling, and allows growth into one direction.

Cell movement emerges from these stiff polymers pushing the cell membrane outwards.

## Our GPU solution
And now for the technical details:
We chose to model the cell in 2D, since 3D isn’t strictly necessary to model this phenomenon. As a bonus, a 2D cell slice is much easier to see what's happening inside.

To make things scale and interactive, we forced ourselves to prevent exponential scaling of our simulation with environment or particle number.

### Segments as linked lists

The fundamental unit of the simulation is a segment. Both actin filaments and the cell membrane are built from segments. Each is modeled as a particles that lives in GPU storage buffers, storing a 2D position, an orientation, and two neighbor indices: head and tail. This makes every filament a linked list on the GPU. Whether a segment is a free monomer, the plus-end of a growing polymer, or an interior link. All of that is encoded purely by which neighbors it points to. The membrane is the same data structure, just a separate circular chain.

### Threadmilling

<img width= "70%" src="/images/actin_simple.png" alt="actin simulation diagram">

A simplified view of what's happening. The membrane is blue, actin monomers are green, polymers are red. The white dots are the sensors of the polymer's head particle, scanning for nearby monomers to bind. The purple field is the area where a binding event can happen.

Each step, free monomers search for nearby polymer plus-ends and bind with a small probability. Minus-ends detach with another small probability. Together this yields threadmilling: filaments grow at one end and shrink at the other, recycling monomers continuously.

Polymerization is not uniform across space. A 2D signal field centered on the cell membrane modulates the local binding rate: Where the signal is high, actin grows faster.
This probability field is modulated by the cell-membrane which activates it whenever a 'food source' is closeby. In our case we just use a mouseclick/drag as the foodsource.

### Physics with position-based dynamics

Once segments form chains, they need to behave like stiff filaments. We use extended position-based dynamics (XPBD) to enforce distance constraints (keeping consecutive segments at a fixed rest length) and bending constraints (pulling each segment toward the midpoint of its neighbors). The compliance parameter controls filament stiffness: Stiffer filaments push more forcefully against the membrane. Both constraints run in multiple parallel passes per frame, using an alternating pass-ID scheme so neighboring segments never update simultaneously (Gaus-seidel strategy, opposed to Jacobi, where everything is simultaneously updated).

### Spatial lookup via textures

The classic bottleneck in particle simulations is neighbor-finding. Rather than building spatial hash tables, we use the GPU's texture hardware directly. Each frame, every segment writes its ID into a 2D index texture at its position. Lookups become O(1): to find what's near a point, just sample the texture. Toroidal wrapping handles boundaries. This is the same stigmergic trick I leaned on to get [an order of magnitude more boids](/blog/order-of-magnitude-boids), where agents wrote to a texture instead of reading the global agent buffer. Keeping all these fields manageable came down to texture arrays, which I wrote up separately in [minimizing WGSL texture plumbing](/blog/minimizing-wgsl-texture-plumbing).

A second set of texture layers tracks steric density: How crowded each region is with monomers, polymers, or membrane. These fields are Gaussian-blurred each frame, which makes particles repel each other at short range without explicit pairwise force calculations.

### The membrane

The membrane is a circular chain of segments that deforms under pressure from polymerizing actin. This deformation is emergent: as filaments grow and stiffen against it, individual membrane segments get pushed outward, and the bending constraints propagate this into a smooth protrusion. protrusion on one part of the cell pulls the rest of the cell with it, or in other words, the cell is locomoting.

We even did an extra segway into vesicle budding, by letting membrane segments also detect other segments nearby via texture lookup. This could split the cell (mitosis) or break off a vesical, all by the basic mechanism of splitting one loop into two.

Anyway, It’s been an incredible deep-dive into biology and emergent systems—thanks for reading!

## Citation

If you'd like to reference this work, you can cite it as:

> Szep, G., & Tensen, M. (2026). *Emergent 2D Cell Locomotion with Actin Polymerization*. Retrieved from https://marktension.nl/blog/cell-locomotion-through-actin-polymerization

BibTeX:

```bibtex
@misc{szep_tension_2026_actin,
  author       = {Szep, Grisha and Tensen, Mark},
  title        = {Emergent 2D Cell Locomotion with Actin Polymerization},
  year         = {2026},
  howpublished = {\url{https://marktension.nl/blog/cell-locomotion-through-actin-polymerization}},
  note         = {Accessed: \today}
}
```