## The mathematics in the puzzle

A swarm selects a set of vertices. Its indicator vector `v` contributes the
rank-one square `vvᵀ` over the two-element field. Only entries on the
vertices and edges of the graph are read, and contributions combine by parity.
Players look for a shortest sum of allowed swarms that reproduces the target
pattern. Day mode allows arbitrary subsets. Night mode restricts each swarm to
a clique, so the same graph gives two different optimization problems.

## What the software makes visible

The board lets a player try a decomposition before working through the matrix
notation. The matrix and certificate panel connects successful moves back to
their rank-one terms. A certificate checks the decomposition for that play
session. The profile records no independent assessment or measured engagement.

The visible title and rules are documented in the
[pinned game source](https://github.com/tsincla-purdue/ladybugs/blob/10ee85a8908eb54bbf0f7e80c919d5310cc21068/index.html).
The browser tab uses “Garden Swarms — Day & Night” as its title.
