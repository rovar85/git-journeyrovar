---
track: dsa
title: "Graphs 2: union-find, spanning trees, two-colouring, cycles and negative costs"
short: Graphs 2
sub: "Seven graph problems that follow on from lesson 8: counting groups, union-find, splitting into two teams, cycles in dependencies, the cheapest network (minimum spanning tree), routes with negative costs (Bellman-Ford) and BFS from many starting points."
---

@setup dsapractice

:::goals
- count **connected groups** and say how many links would join them
- keep groups up to date as links arrive with **union-find** (disjoint set union)
- check whether a graph can be split into **two teams** (bipartite, two-colouring)
- find a **cycle in a directed graph** with depth-first search and three colours
- build the **cheapest network** that connects everything (Kruskal's minimum spanning tree)
- handle **negative costs** with Bellman-Ford and recognise a negative cycle
- run **one BFS from many starting points** at once
:::

## The ideas in this lesson

Lesson 8 covered the four graph tools most interviews start with: BFS, DFS, topological sort and Dijkstra. This lesson adds the next layer: the patterns behind "groups", "teams", "loops", "cheapest network" and "costs that can be negative".

| Question | Algorithm | Cost |
|---|---|---|
| How many separate groups? How many links join them all? | BFS or DFS from every unvisited node | O(V + E) |
| Groups change as links arrive; are a and b connected now? | Union-find with path compression | almost O(1) per link |
| Can the nodes be split into two sides with every edge crossing? | BFS colouring with two colours | O(V + E) |
| Is there a loop in a directed graph? | DFS with white, grey and black nodes | O(V + E) |
| Cheapest set of edges connecting every node | Kruskal: sort edges, add with union-find | O(E log E) |
| Cheapest path when some costs are negative | Bellman-Ford: relax every edge V − 1 times | O(V × E) |
| Distance from the *nearest* of several sources | BFS that starts with all sources in the queue | O(V + E) |

Two words come up again and again. A **connected component** is a group of nodes that can all reach each other. A **spanning tree** uses exactly V − 1 edges to connect all V nodes without a loop; the **minimum** spanning tree is the one with the smallest total cost.

For DevOps and data work: connected components are "which servers can talk to each other", union-find is how you merge duplicate customer records as matches arrive, cycle detection is "this Terraform or Airflow dependency graph has a loop", and the spanning tree is "the cheapest set of network links that connects every site".

## The problems

7 problems: 5 medium, 2 hard.

### 11.1 · Medium · How many links to connect every server?

There are `n` servers numbered 0 to n-1, and `links` is a list of `[a, b]` two-way network links. Return the smallest number of new links needed so that every server can reach every other one.

**Example:** `solve(5, [[0, 1], [1, 2], [3, 4]])  ->  1   (groups {0, 1, 2} and {3, 4}; one link joins them)`

**Write:** `def solve(n, links):` · 5 tests.

:::answer Hint
Count the connected groups. Joining g groups in a chain takes g − 1 links.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s11_1.py <<'EOF'
def solve(n, links):
    graph = [[] for _ in range(n)]
    for a, b in links:
        graph[a].append(b)
        graph[b].append(a)
    seen = set()
    groups = 0
    for start in range(n):
        if start in seen:
            continue
        groups += 1                    # a new group: visit everything it can reach
        seen.add(start)
        stack = [start]
        while stack:
            node = stack.pop()
            for nxt in graph[node]:
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    return max(groups - 1, 0)
EOF
python3 check.py 11.1 s11_1.py
```

Each server and link is looked at once: O(V + E). The same loop answers "how many groups?" (return `groups`) and "which servers are cut off?" (keep the nodes of each group).
:::

### 11.2 · Medium · Groups after every new link (union-find)

There are `n` servers, each in its own group. Links arrive one at a time in `links`. After each link, record how many separate groups there are. Return the list of counts.

**Example:** `solve(5, [[0, 1], [2, 3], [1, 0], [3, 4], [0, 4]])  ->  [4, 3, 3, 2, 1]`

**Write:** `def solve(n, links):` · 4 tests.

:::answer Hint
Re-running a search after every link is O(links × (V + E)). Instead keep a `parent` list: each group has one representative ("root"). `find` follows parents up to the root; `union` points one root at the other. Two servers are already connected if they have the same root.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s11_2.py <<'EOF'
def solve(n, links):
    parent = list(range(n))            # everyone starts as their own root
    size = [1] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]   # path compression: skip a level each time
            x = parent[x]
        return x

    groups = n
    counts = []
    for a, b in links:
        ra, rb = find(a), find(b)
        if ra != rb:                   # two different groups: merge them
            if size[ra] < size[rb]:
                ra, rb = rb, ra        # hang the smaller tree under the bigger one
            parent[rb] = ra
            size[ra] += size[rb]
            groups -= 1
        counts.append(groups)
    return counts
EOF
python3 check.py 11.2 s11_2.py
```

With **path compression** and **union by size**, each `find` is effectively constant time (the inverse Ackermann function, below 5 for any real input). Union-find is the standard answer whenever links only ever *arrive*: merging duplicate records, Kruskal's algorithm in 11.5, and "redundant connection" questions (the first link whose two ends already share a root closes a loop).
:::

### 11.3 · Medium · Split into two teams

`n` people are numbered 0 to n-1. Each pair in `pairs` means those two people must be in **different** teams. Return `True` if everyone can be put into one of two teams so that every pair is split, otherwise `False`.

**Example:** `solve(3, [[0, 1], [1, 2], [2, 0]])  ->  False   (a triangle: someone always ends up with a rival)`

**Write:** `def solve(n, pairs):` · 5 tests.

:::answer Hint
Colour each person 0 or 1 with BFS: every neighbour gets the opposite colour. If you ever find a neighbour that already has *your* colour, it is impossible. Start a new BFS from every uncoloured person, because the graph may have several groups.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s11_3.py <<'EOF'
from collections import deque

def solve(n, pairs):
    graph = [[] for _ in range(n)]
    for a, b in pairs:
        graph[a].append(b)
        graph[b].append(a)
    team = [-1] * n                    # -1 means "not placed yet"
    for start in range(n):
        if team[start] != -1:
            continue
        team[start] = 0
        queue = deque([start])
        while queue:
            person = queue.popleft()
            for rival in graph[person]:
                if team[rival] == -1:
                    team[rival] = 1 - team[person]
                    queue.append(rival)
                elif team[rival] == team[person]:
                    return False       # two rivals on the same team
    return True
EOF
python3 check.py 11.3 s11_3.py
```

A graph that can be two-coloured is called **bipartite**. It fails exactly when there is a loop of odd length, like the triangle. O(V + E). The same check answers "can these jobs run on two machines if conflicting jobs must be separated?"
:::

### 11.4 · Medium · Is there a loop in the dependencies?

There are `n` services. Each `[a, b]` in `edges` means service `a` calls service `b` (a one-way, directed edge). Return `True` if the calls contain a loop (a service that, by following calls, reaches itself), otherwise `False`.

**Example:** `solve(4, [[0, 1], [0, 2], [1, 3], [2, 3]])  ->  False   (a diamond is not a loop)`

**Write:** `def solve(n, edges):` · 5 tests.

:::answer Hint
Depth-first search with three states: **white** (not visited), **grey** (on the current path), **black** (finished). Reaching a grey node means you came back to something still on the path: a loop. Reaching a black node is fine; that is the diamond case.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s11_4.py <<'EOF'
def solve(n, edges):
    graph = [[] for _ in range(n)]
    for a, b in edges:
        graph[a].append(b)
    WHITE, GREY, BLACK = 0, 1, 2
    state = [WHITE] * n
    for start in range(n):
        if state[start] != WHITE:
            continue
        state[start] = GREY
        stack = [(start, iter(graph[start]))]   # an explicit stack avoids Python's recursion limit
        while stack:
            node, calls = stack[-1]
            nxt = next(calls, None)
            if nxt is None:            # all of node's calls explored
                state[node] = BLACK
                stack.pop()
            elif state[nxt] == GREY:   # back on the current path: a loop
                return True
            elif state[nxt] == WHITE:
                state[nxt] = GREY
                stack.append((nxt, iter(graph[nxt])))
    return False
EOF
python3 check.py 11.4 s11_4.py
```

O(V + E). Lesson 8's topological sort detects the same thing a different way (some tasks never become ready); the DFS version can also return the loop itself by keeping the stack. For an **undirected** graph the rule is simpler: during DFS, any visited neighbour other than the one you came from closes a loop (or use union-find: a link whose ends share a root).
:::

### 11.5 · Hard · The cheapest network (minimum spanning tree)

There are `n` sites. Each `[a, b, cost]` in `cables` is a possible two-way cable. Return the smallest total cost of cables that connects every site, or -1 if that is impossible.

**Example:** `solve(4, [[0, 1, 1], [1, 2, 2], [0, 2, 3], [2, 3, 4], [1, 3, 5]])  ->  7   (cables 0-1, 1-2 and 2-3)`

**Write:** `def solve(n, cables):` · 4 tests.

:::answer Hint
Kruskal's algorithm: sort the cables from cheapest, and take each one unless its two ends are already connected (union-find from 11.2). You are done after n − 1 cables.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s11_5.py <<'EOF'
def solve(n, cables):
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = used = 0
    for a, b, cost in sorted(cables, key=lambda c: c[2]):
        ra, rb = find(a), find(b)
        if ra != rb:                   # this cable joins two groups: keep it
            parent[ra] = rb
            total += cost
            used += 1
    return total if used == n - 1 else -1
EOF
python3 check.py 11.5 s11_5.py
```

Sorting dominates: O(E log E). Taking the cheapest safe edge each time is a **greedy** choice that is provably optimal for spanning trees. **Prim's algorithm** gives the same total by growing one tree from a start node with a heap, like Dijkstra; prefer it when the graph is dense.

Note the difference from Dijkstra: Dijkstra minimises the cost from *one* start to each place; the spanning tree minimises the *total* cost of connecting everything. They usually pick different edges.
:::

### 11.6 · Hard · Cheapest route when some costs are negative

`edges` is a list of one-way `[a, b, cost]` steps between places 0 to n-1; a cost can be negative (a refund, a credit). Return the cheapest total cost from place 0 to place n-1. Return `None` if n-1 cannot be reached, and the string `"unbounded"` if you can make the cost as low as you like by going round a loop with a negative total on the way.

**Example:** `solve(4, [[0, 1, 4], [0, 2, 5], [1, 3, 6], [2, 1, -3]])  ->  8   (0 -> 2 -> 1 -> 3)`

**Write:** `def solve(n, edges):` · 5 tests.

:::answer Hint
Bellman-Ford: start with cost 0 at place 0 and infinity elsewhere, then go over every edge and lower `dist[b]` if `dist[a] + cost` is cheaper. A cheapest path without loops has at most n − 1 edges, so n − 1 rounds are enough. If something can *still* get cheaper afterwards, there is a negative loop; mark everything it can reach and check whether n-1 is among them.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s11_6.py <<'EOF'
def solve(n, edges):
    INF = float("inf")
    dist = [INF] * n
    dist[0] = 0
    for _ in range(n - 1):             # n - 1 rounds of relaxing every edge
        changed = False
        for a, b, cost in edges:
            if dist[a] != INF and dist[a] + cost < dist[b]:
                dist[b] = dist[a] + cost
                changed = True
        if not changed:
            break                      # nothing improved: finished early
    if dist[n - 1] == INF:
        return None
    endless = set()                    # places a negative loop can keep making cheaper
    for _ in range(n):
        for a, b, cost in edges:
            if dist[a] != INF and (dist[a] + cost < dist[b] or a in endless):
                dist[b] = min(dist[b], dist[a] + cost)
                endless.add(b)
    return "unbounded" if n - 1 in endless else dist[n - 1]
EOF
python3 check.py 11.6 s11_6.py
```

O(V × E), slower than Dijkstra, but it is correct with negative costs, and it **detects negative cycles**, which Dijkstra cannot. A negative loop that cannot reach the destination does not matter; that is why the extra rounds only spread the "endless" mark forwards. **Floyd-Warshall** answers the same question for *every* pair of places in O(V³), fine for a few hundred nodes.
:::

### 11.7 · Medium · Minutes until every machine is patched (BFS from many starts)

`grid` is a list of strings: `P` a patched machine, `U` an unpatched machine, `0` an empty slot. Every minute, each patched machine patches its unpatched neighbours (up, down, left, right). Return the minutes until no unpatched machine is left, or -1 if some can never be reached.

**Example:** `solve(["PU0", "UU0", "0UU"])  ->  4`

**Write:** `def solve(grid):` · 5 tests.

:::answer Hint
Do not run one BFS per patched machine. Put **all** patched machines in the queue at time 0, then run one BFS: each cell is reached first by its nearest source.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s11_7.py <<'EOF'
from collections import deque

def solve(grid):
    rows, cols = len(grid), len(grid[0])
    queue = deque()
    unpatched = 0
    for r in range(rows):
        for c in range(cols):
            if grid[r][c] == "P":
                queue.append((r, c, 0))    # every source starts at minute 0
            elif grid[r][c] == "U":
                unpatched += 1
    seen = {(r, c) for r, c, _ in queue}
    minutes = 0
    while queue:
        y, x, t = queue.popleft()
        minutes = max(minutes, t)
        for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= ny < rows and 0 <= nx < cols and grid[ny][nx] == "U" and (ny, nx) not in seen:
                seen.add((ny, nx))
                unpatched -= 1
                queue.append((ny, nx, t + 1))
    return minutes if unpatched == 0 else -1
EOF
python3 check.py 11.7 s11_7.py
```

**Multi-source BFS**: O(rows × cols), however many sources there are. It answers "distance to the nearest exit, hospital or replica" and grid escape problems where danger spreads (start one BFS from all dangers, another from the person, and compare arrival times).
:::

## Practise on the original sites

These are well-known practice problems for the same patterns, on LeetCode and the CSES problem set (cses.fi). Solve ours first, then try them. Several lists online repeat the same problems under different headings, so here each appears once, under the pattern it really uses.

| Pattern | Problems |
|---|---|
| Groups and grids | [Number of Islands](https://leetcode.com/problems/number-of-islands/), [Counting Rooms](https://cses.fi/problemset/task/1192), [Clone Graph](https://leetcode.com/problems/clone-graph/), [Building Roads](https://cses.fi/problemset/task/1666), [Flight Routes Check](https://cses.fi/problemset/task/1682) (strongly connected) |
| Grids with BFS | [Labyrinth](https://cses.fi/problemset/task/1193), [Monsters](https://cses.fi/problemset/task/1194) (multi-source BFS) |
| Shortest paths | [Network Delay Time](https://leetcode.com/problems/network-delay-time/), [Shortest Routes I](https://cses.fi/problemset/task/1671) (Dijkstra), [Shortest Routes II](https://cses.fi/problemset/task/1672) (Floyd-Warshall), [High Score](https://cses.fi/problemset/task/1673) (Bellman-Ford), [Flight Discount](https://cses.fi/problemset/task/1195) (Dijkstra with a state) |
| Task order | [Course Schedule II](https://leetcode.com/problems/course-schedule-ii/), [Course Schedule](https://cses.fi/problemset/task/1679), [Course Schedule II (CSES)](https://cses.fi/problemset/task/1757) |
| Loops | [Round Trip](https://cses.fi/problemset/task/1669) (undirected), [Round Trip II](https://cses.fi/problemset/task/1678) (directed) |
| Union-find and spanning trees | [Road Construction](https://cses.fi/problemset/task/1676) (union-find), [Road Reparation](https://cses.fi/problemset/task/1675) (minimum spanning tree) |
| Two teams | [Building Teams](https://cses.fi/problemset/task/1668), [Is Graph Bipartite?](https://leetcode.com/problems/is-graph-bipartite/) |

## How do you know which graph algorithm to use?

:::say
I start from the question. Groups or reachability: BFS or DFS, or union-find if links keep arriving. Fewest steps with equal costs: BFS, from all sources at once if there are several. Different non-negative costs: Dijkstra; negative costs or a possible negative loop: Bellman-Ford. Dependencies: a topological sort, or DFS with three colours to find a loop. Cheapest network connecting everything: Kruskal's spanning tree with union-find. Then I check the input size against the complexity before I write code.
:::

:::recap
- Count connected groups with BFS or DFS; joining g groups takes g − 1 links.
- Union-find keeps groups up to date as links arrive, in almost constant time per link.
- A graph splits into two teams (bipartite) unless it has an odd loop; check by colouring.
- DFS with white, grey and black finds loops in directed graphs.
- Kruskal: sort edges, keep each one that joins two groups: the minimum spanning tree.
- Bellman-Ford handles negative costs and detects negative loops, in O(V × E).
- Multi-source BFS starts every source in the queue at distance 0.
:::

```quiz
? Links between servers arrive one at a time and after each one you must say how many groups exist. What is the best structure?
+ Union-find (disjoint set union)
- A new BFS after every link
- A heap
- A topological sort
! Union-find merges two groups in almost constant time; a full search after every link repeats work.

? Which graph can NOT be split into two teams where every edge crosses between the teams?
+ A triangle (a loop of three)
- A square (a loop of four)
- A single line of five nodes
- Two nodes with no edge
! A graph is bipartite exactly when it has no loop of odd length.

? In a directed graph, DFS reaches a node that is BLACK (already finished). What does that mean?
+ Nothing wrong: it was explored on another path, as in a diamond
- There is a loop
- The graph is disconnected
- The search must restart
! Only reaching a GREY node, one still on the current path, means a loop.

? Why use Bellman-Ford instead of Dijkstra?
+ Some costs are negative, or you must detect a negative loop
- The graph has more than 1,000 nodes
- All costs are equal
- You need every node's neighbours
! Dijkstra assumes a finished node can never get cheaper, which negative costs break.

? What does a minimum spanning tree minimise?
+ The total cost of edges that connect every node
- The cost from one start node to each node
- The number of edges on the longest path
- The number of groups
! Dijkstra minimises cost from one start; the spanning tree minimises the whole network's cost.
```
