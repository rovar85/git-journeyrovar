---
track: dsa
title: "Trees 2: diameter, lowest common ancestor, tree DP, rebuilding a tree and rerooting"
short: Trees 2
sub: "Nine tree problems that follow on from lesson 7: the longest path in a tree, the lowest common ancestor, distances between nodes, everything K steps away, dynamic programming on trees, path sums, rebuilding a tree from two traversals, and two harder patterns: rerooting and binary lifting."
---

@setup dsapractice

:::goals
- find the **diameter** (longest path) of a tree with two breadth-first searches
- find the **lowest common ancestor** of two nodes and use it for **distances**
- treat a tree as a graph to find everything **K steps away**
- solve **dynamic programming on trees** by returning two answers from each subtree
- count **path sums** with a running total and a dictionary
- **rebuild a tree** from its preorder and inorder lists
- recognise the harder patterns: **rerooting** and **binary lifting**
:::

## The ideas in this lesson

Lesson 7 covered depth, level order and search trees. Most harder tree questions use one of five ideas:

| Idea | What it means | Used for |
|---|---|---|
| **Return several values** from a recursive call | Each subtree reports what its parent needs, for example (best if I am taken, best if I am not) | Tree DP, diameter, balanced checks |
| **The lowest common ancestor (LCA)** | The deepest node that has both nodes below it | Distances, "who is the shared manager?" |
| **A tree is a graph** | Add parent links, then BFS in all directions | Nodes K steps away, a fire spreading through a tree |
| **Prefix sums along the path** | Keep running totals of the root-to-here path in a dictionary | Count paths that add up to a target |
| **Rerooting** | Compute the answer for one root, then move the root to a neighbour and adjust | "The answer for every node" in O(n) instead of O(n²) |

Two input styles appear. **Binary trees** come as a level-order list, such as `[3, 5, 1, 6, 2, 0, 8, None, None, 7, 4]`; the checker builds the `Tree` nodes for you (`node.val`, `node.left`, `node.right`), as in lesson 7. **General trees** come as an edge list with n nodes and n − 1 edges.

Where you meet trees at work: file systems and directory sizes, organisation charts (the shared manager is an LCA), XML and JSON documents, network topologies without loops, and the query plans of a database.

## The problems

9 problems: 7 medium, 2 hard.

### 12.1 · Medium · The longest path in a network tree (diameter)

A network of `n` switches has no loops: `edges` lists its n − 1 cables `[a, b]`. Return the number of cables on the longest path between any two switches.

**Example:** `solve(5, [[0, 1], [1, 2], [1, 3], [3, 4]])  ->  3   (2 - 1 - 3 - 4)`

**Write:** `def solve(n, edges):` · 4 tests.

:::answer Hint
Run BFS from any node; the farthest node you reach is one end of a longest path. Run BFS again from that end; the farthest distance is the diameter.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_1.py <<'EOF'
from collections import deque

def solve(n, edges):
    if n <= 1:
        return 0
    graph = [[] for _ in range(n)]
    for a, b in edges:
        graph[a].append(b)
        graph[b].append(a)

    def farthest(start):
        dist = {start: 0}
        queue = deque([start])
        last = start
        while queue:
            node = queue.popleft()
            last = node                # BFS visits nodes in order of distance
            for nxt in graph[node]:
                if nxt not in dist:
                    dist[nxt] = dist[node] + 1
                    queue.append(nxt)
        return last, dist[last]

    end, _ = farthest(0)
    _, length = farthest(end)
    return length
EOF
python3 check.py 12.1 s12_1.py
```

Two BFS runs: O(n). Trying BFS from every node also works but costs O(n²). For a **binary tree** the usual version is recursive: each node returns its height, and the diameter through a node is left height + right height.
:::

### 12.2 · Medium · The lowest common ancestor

`root` is a binary tree with distinct values; `p` and `q` are values in it. Return the value of their **lowest common ancestor**: the deepest node with both p and q in its subtree (a node counts as its own descendant).

**Example:** `solve([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], 5, 4)  ->  5   (4 is below 5)`

**Write:** `def solve(root, p, q):` · 4 tests.

:::answer Hint
Ask each subtree: "did you find p or q?" If the left subtree finds one and the right subtree finds the other, this node is the answer. If only one side finds something, pass that up.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_2.py <<'EOF'
def solve(root, p, q):
    def find(node):
        if node is None or node.val in (p, q):
            return node                # found one of them (or nothing)
        left, right = find(node.left), find(node.right)
        if left and right:
            return node                # p on one side, q on the other
        return left or right
    answer = find(root)
    return answer.val if answer else None
EOF
python3 check.py 12.2 s12_2.py
```

One pass: O(n) time, O(height) memory for the recursion. In a **binary search tree** it is even simpler: walk down from the root while both values are on the same side. When you must answer many LCA questions on one big tree, use binary lifting (problem 12.9).
:::

### 12.3 · Medium · Distance between two nodes

`root` is a binary tree with distinct values. Return the number of edges on the path between the nodes with values `p` and `q`.

**Example:** `solve([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], 5, 0)  ->  3   (5 - 3 - 1 - 0)`

**Write:** `def solve(root, p, q):` · 4 tests.

:::answer Hint
The path goes up from p to the lowest common ancestor and down to q. So the distance is depth(p) + depth(q), both measured from the LCA.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_3.py <<'EOF'
def solve(root, p, q):
    def lca(node):
        if node is None or node.val in (p, q):
            return node
        left, right = lca(node.left), lca(node.right)
        return node if left and right else (left or right)

    def depth(node, target, d):
        if node is None:
            return -1
        if node.val == target:
            return d
        found = depth(node.left, target, d + 1)
        return found if found != -1 else depth(node.right, target, d + 1)

    top = lca(root)
    return depth(top, p, 0) + depth(top, q, 0)
EOF
python3 check.py 12.3 s12_3.py
```

O(n). The formula generalises to any tree: distance(a, b) = depth(a) + depth(b) − 2 × depth(LCA). That is how CSES "Distance Queries" is solved for many queries at once, with binary lifting for the LCA.
:::

### 12.4 · Medium · Everything K steps away

`root` is a binary tree with distinct values. Return, sorted, the values of all nodes exactly `k` edges away from the node with value `target`, in any direction (down, or up through parents).

**Example:** `solve([3, 5, 1, 6, 2, 0, 8, None, None, 7, 4], 5, 2)  ->  [1, 4, 7]`

**Write:** `def solve(root, target, k):` · 5 tests.

:::answer Hint
A node only knows its children. Record each node's parent first, then the tree is an undirected graph: BFS from the target for k rounds.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_4.py <<'EOF'
def solve(root, target, k):
    parent, start = {}, None
    stack = [root] if root else []
    while stack:                       # one pass: parents, and find the target
        node = stack.pop()
        if node.val == target:
            start = node
        for child in (node.left, node.right):
            if child:
                parent[child] = node
                stack.append(child)
    if start is None:
        return []
    seen = {start}
    frontier = [start]
    for _ in range(k):                 # BFS, one ring at a time
        ring = []
        for node in frontier:
            for nxt in (node.left, node.right, parent.get(node)):
                if nxt and nxt not in seen:
                    seen.add(nxt)
                    ring.append(nxt)
        frontier = ring
    return sorted(node.val for node in frontier)
EOF
python3 check.py 12.4 s12_4.py
```

O(n). Turning a tree into a graph with parent links is the trick behind "how long until a fire starting at this node burns the whole tree" and "all servers within two hops of a failed switch".
:::

### 12.5 · Medium · Pick nodes, but never a parent and its child (tree DP)

Each node of the binary tree `root` has a value (a reward). Choose nodes to collect so that you never choose both a node and its direct child. Return the largest total.

**Example:** `solve([3, 4, 5, 1, 3, None, 1])  ->  9   (4 + 5)`

**Write:** `def solve(root):` · 4 tests.

:::answer Hint
For every node return two numbers: the best total if this node **is** chosen (then its children are not) and the best total if it **is not** chosen (then each child may or may not be).
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_5.py <<'EOF'
def solve(root):
    def best(node):
        if node is None:
            return 0, 0                # (taken, not taken)
        left_taken, left_free = best(node.left)
        right_taken, right_free = best(node.right)
        taken = node.val + left_free + right_free
        free = max(left_taken, left_free) + max(right_taken, right_free)
        return taken, free
    return max(best(root))
EOF
python3 check.py 12.5 s12_5.py
```

O(n). This is the shape of almost every **tree DP**: decide what each subtree must report, combine children's answers at the parent, answer at the root. It is lesson 9's "house robber" problem moved from a line onto a tree. CSES "Tree Matching" (choose edges, no shared node) uses the same two-state idea.
:::

### 12.6 · Medium · Count the paths that add up to a target

Count the downward paths in the binary tree `root` (from any node to any node below it, possibly a single node) whose values add up to `target`. Values may be negative.

**Example:** `solve([10, 5, -3, 3, 2, None, 11, 3, -2, None, 1], 8)  ->  3`

**Write:** `def solve(root, target):` · 5 tests.

:::answer Hint
Lesson 3's "subarrays with sum k", on a tree. Keep running totals of the path from the root to the current node in a dictionary. A path ending here adds up to the target when an earlier running total equals current − target. Remove the current total when you go back up.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_6.py <<'EOF'
from collections import defaultdict

def solve(root, target):
    seen = defaultdict(int)
    seen[0] = 1                        # the empty path before the root

    def walk(node, running):
        if node is None:
            return 0
        running += node.val
        found = seen[running - target] # paths that end here and add up to target
        seen[running] += 1
        found += walk(node.left, running) + walk(node.right, running)
        seen[running] -= 1             # leaving this node: it is no longer on the path
        return found

    return walk(root, 0)
EOF
python3 check.py 12.6 s12_6.py
```

O(n) instead of O(n²) for starting a search at every node. Forgetting to remove the total on the way back up is the classic bug: paths would then jump between branches.
:::

### 12.7 · Medium · Rebuild a tree from two traversals

`preorder` lists a binary tree's values root first (root, left subtree, right subtree); `inorder` lists them left subtree, root, right subtree. Values are distinct. Rebuild the tree and return its root (`Tree` nodes from `ds.py`; the checker turns your tree back into a level-order list).

**Example:** `solve([3, 9, 20, 15, 7], [9, 3, 15, 20, 7])  ->  the tree [3, 9, 20, None, None, 15, 7]`

**Write:** `def solve(preorder, inorder):` · 5 tests.

:::answer Hint
The first preorder value is the root. Its position in `inorder` splits the rest into the left and right subtrees. Use a dictionary of positions, so each split is O(1).
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_7.py <<'EOF'
from ds import Tree

def solve(preorder, inorder):
    where = {v: i for i, v in enumerate(inorder)}
    next_root = [0]                    # position in preorder of the next root to place

    def build(lo, hi):                 # build the subtree whose values are inorder[lo..hi]
        if lo > hi:
            return None
        value = preorder[next_root[0]]
        next_root[0] += 1
        node = Tree(value)
        node.left = build(lo, where[value] - 1)
        node.right = build(where[value] + 1, hi)
        return node

    return build(0, len(inorder) - 1)
EOF
python3 check.py 12.7 s12_7.py
```

O(n) with the dictionary; searching `inorder` each time is O(n²). Build the left subtree before the right, because that is the order preorder lists them. The same idea rebuilds a tree from postorder and inorder (take roots from the end).
:::

### Harder patterns: rerooting and binary lifting

The last two problems are common in competitive programming (the CSES tree section) and appear in some senior interviews. Each one turns "answer a question for every node, or for many queries" from O(n²) into O(n) or O(n log n).

### 12.8 · Hard · Total distance from every node (rerooting)

A tree has `n` nodes and the `edges` list. For every node, return the sum of its distances to all other nodes.

**Example:** `solve(6, [[0, 1], [0, 2], [2, 3], [2, 4], [2, 5]])  ->  [8, 12, 6, 10, 10, 10]`

**Write:** `def solve(n, edges):` · 4 tests.

:::answer Hint
Root the tree at 0. First pass (children before parents): compute each subtree's size and the sum of distances from its root to its own subtree. Second pass (parents before children): moving the root from a parent p to a child c brings size(c) nodes one step closer and the other n − size(c) nodes one step further: answer(c) = answer(p) − size(c) + (n − size(c)).
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_8.py <<'EOF'
def solve(n, edges):
    graph = [[] for _ in range(n)]
    for a, b in edges:
        graph[a].append(b)
        graph[b].append(a)
    order, parent = [], [-1] * n       # an order where every parent comes before its children
    seen = [False] * n
    stack = [0] if n else []
    if n:
        seen[0] = True
    while stack:
        node = stack.pop()
        order.append(node)
        for nxt in graph[node]:
            if not seen[nxt]:
                seen[nxt] = True
                parent[nxt] = node
                stack.append(nxt)
    size = [1] * n                     # nodes in each subtree
    down = [0] * n                     # sum of distances from a node to its own subtree
    for node in reversed(order):       # children first
        p = parent[node]
        if p >= 0:
            size[p] += size[node]
            down[p] += down[node] + size[node]
    answer = [0] * n
    for node in order:                 # parents first: move the root one step at a time
        p = parent[node]
        answer[node] = down[node] if p < 0 else answer[p] - size[node] + (n - size[node])
    return answer
EOF
python3 check.py 12.8 s12_8.py
```

Two passes: O(n). Running BFS from every node gives the same answer in O(n²), far too slow for 200,000 nodes. Rerooting works whenever the answer for a child can be computed from the parent's answer with a small correction. The solution uses explicit orders, not recursion, because a 200,000-node chain would exceed Python's recursion limit.
:::

### 12.9 · Hard · The k-th manager (binary lifting)

`boss[i]` is the manager of employee `i` (`boss[0]` is -1: the CEO). For each query `[x, k]` in `queries`, return employee x's k-th manager up the chain (k = 0 is x itself), or -1 if the chain is shorter.

**Example:** `solve([-1, 0, 0, 1, 3], [[4, 1], [4, 3], [4, 4]])  ->  [3, 0, -1]`

**Write:** `def solve(boss, queries):` · 3 tests.

:::answer Hint
Walking up one step at a time is O(k) per query. Instead precompute `up[j][v]`, the 2^j-th manager of v: `up[0]` is `boss`, and `up[j][v] = up[j-1][ up[j-1][v] ]`. Then answer k by jumping by the powers of two in k's binary form.
:::

:::answer Solution
```run
cd ~/lab/dsa
cat > s12_9.py <<'EOF'
def solve(boss, queries):
    n = len(boss)
    levels = max(1, n.bit_length())    # 2**levels > n, so longer jumps always leave the tree
    up = [boss[:]]                     # up[j][v] = the 2**j-th manager of v
    for j in range(1, levels):
        prev = up[-1]
        up.append([-1 if prev[v] == -1 else prev[prev[v]] for v in range(n)])
    answers = []
    for x, k in queries:
        j = 0
        while k and x != -1:
            if k & 1:                  # this power of two is part of k
                x = up[j][x] if j < levels else -1
            k >>= 1
            j += 1
        answers.append(x)
    return answers
EOF
python3 check.py 12.9 s12_9.py
```

Building the table is O(n log n); each query is O(log n). Binary lifting also gives the **LCA** for many queries: lift the deeper node to the same depth, then lift both by the largest jumps that keep them different. The other competitive-programming staple, **subtree and path queries** with updates (CSES "Subtree Queries", "Path Queries"), flattens the tree with an Euler tour into a list, so every subtree becomes a contiguous range, then uses a Fenwick or segment tree for range sums.
:::

## Practise on the original sites

Problems on LeetCode and the CSES problem set (cses.fi) for the same patterns. Find Distance in a Binary Tree is a LeetCode Premium problem; our 12.3 is the same exercise.

| Pattern | Problems |
|---|---|
| Diameter and distances | [Tree Diameter](https://cses.fi/problemset/task/1131), [Distance Queries](https://cses.fi/problemset/task/1135), [Find Distance in a Binary Tree](https://leetcode.com/problems/find-distance-in-a-binary-tree/) (Premium), [All Nodes Distance K](https://leetcode.com/problems/all-nodes-distance-k-in-binary-tree/) |
| Rerooting and sums of distances | [Tree Distances I](https://cses.fi/problemset/task/1132), [Tree Distances II](https://cses.fi/problemset/task/1133), [Sum of Distances in Tree](https://leetcode.com/problems/sum-of-distances-in-tree/) |
| Lowest common ancestor and binary lifting | [Company Queries I](https://cses.fi/problemset/task/1687), [Company Queries II](https://cses.fi/problemset/task/1688), [LCA of Deepest Leaves](https://leetcode.com/problems/lowest-common-ancestor-of-deepest-leaves/) |
| Tree DP | [Subordinates](https://cses.fi/problemset/task/1674), [Tree Matching](https://cses.fi/problemset/task/1130), [House Robber III](https://leetcode.com/problems/house-robber-iii/) |
| Path sums and queries | [Path Sum III](https://leetcode.com/problems/path-sum-iii/), [Subtree Queries](https://cses.fi/problemset/task/1137), [Path Queries](https://cses.fi/problemset/task/1138) (Euler tour plus a Fenwick tree) |
| Building trees | [Construct Binary Tree from Preorder and Inorder Traversal](https://leetcode.com/problems/construct-binary-tree-from-preorder-and-inorder-traversal/) |

## How do you approach a tree problem in an interview?

:::say
I ask what each subtree must report to its parent, and write the recursion around that: a height for the diameter, a found-node for the lowest common ancestor, two totals for tree DP. If the question looks sideways or upwards, like everything K steps away, I add parent links and treat the tree as a graph. For answers at every node I look for rerooting, and for many ancestor queries, binary lifting. I state O(n) time and O(height) recursion depth, and for deep trees I mention an explicit stack because of Python's recursion limit.
:::

:::recap
- The diameter: BFS to the farthest node, then BFS again from there.
- The LCA is the node where p and q are found on different sides; distance = depth(p) + depth(q) from the LCA.
- Add parent links to search a tree in every direction.
- Tree DP: each subtree returns the few numbers its parent needs.
- Path sums: running totals in a dictionary, removed on the way back up.
- Preorder gives roots; inorder splits left from right.
- Rerooting answers "for every node" in O(n); binary lifting answers ancestor queries in O(log n).
:::

```quiz
? How do you find the diameter of a general tree in O(n)?
+ BFS from any node to the farthest node, then BFS from that node
- BFS from every node
- Sort the edges
- Topological sort
! The farthest node from any start is always one end of a longest path.

? In the recursive lowest-common-ancestor solution, when is the current node the answer?
+ When p is found in one subtree and q in the other
- When it is the root
- When it has two children
- When its value lies between p and q in any binary tree
! Ordering by value only works in a binary search tree.

? Why must path-sum counting remove the running total when it returns from a node?
+ Otherwise paths would combine nodes from different branches
- To save memory only
- Because Python dictionaries cannot hold negative keys
- It does not matter
! The dictionary must describe only the current root-to-node path.

? In tree DP for "never pick a parent and its child", what does each node return?
+ The best total if it is picked, and the best if it is not
- Only the best total
- The height of its subtree
- The number of nodes below it
! Two states let the parent combine children correctly.

? What does binary lifting precompute?
+ For each node, its 1st, 2nd, 4th, 8th ... ancestor
- The depth of every node only
- The sum of every subtree
- A sorted list of values
! Any k is a sum of powers of two, so k steps take O(log k) jumps.
```
