---
track: secops
title: "Kubernetes security is Linux security"
short: Linux under Kubernetes
sub: Containers are processes on a shared kernel. See namespaces, capabilities and seccomp on a real Linux machine, map each securityContext setting to the kernel feature it controls, and walk the five layers of cluster security.
---

:::goals
- explain why a container is a process, not a small virtual machine
- see namespaces and capabilities on a real system
- map securityContext fields to Linux features
- walk the layers of Kubernetes security and know where AI tools help and where they mislead
:::

:::note Runs on a real Linux machine
These commands use `unshare` and `capsh` and read `/proc`, which the in-page lab cannot do; the output below is from a real run. Any Linux machine or Codespaces works.
:::

## 1. A container is a process with blinkers on

Unix has had isolation ideas for decades (chroot in 1979, FreeBSD jails in 2000). Linux containers combine kernel features added since 2002:

- **Namespaces** change what a process can **see**: its own process list (pid), network stack (net), mounts, hostname, users.
- **cgroups** limit what it can **use**: CPU, memory, number of processes.
- **Capabilities** split root's power into pieces (bind low ports, change file owners, load modules...).
- **seccomp** filters which **system calls** it may make; **AppArmor/SELinux** restrict files and actions.

All containers on a node share **one kernel**. A kernel bug, a privileged container, or a mounted host path can turn a container problem into a node problem.

```run
mkdir -p ~/lab/sec && cd ~/lab/sec
cat > linux_ns.sh <<'EOF'
echo "--- my capabilities (a normal user has none):"; grep -E '^Cap(Eff|Prm)' /proc/self/status
echo "--- what root in a default container keeps:"; capsh --decode=00000000a80425fb | tr ',' '\n' | sed 's/^.*=//' | paste -sd' '
echo "--- my namespaces:"; ls /proc/self/ns | paste -sd' '
echo "--- network interfaces here:"; awk -F: 'NR>2{printf "%s ", $1}' /proc/net/dev; echo
echo "--- inside a new user+network namespace:"; unshare -r -n sh -c 'echo "uid inside: $(id -u)"; awk -F: "NR>2{printf \"%s \", \$1}" /proc/net/dev; echo; grep CapEff /proc/self/status; cat /proc/sys/kernel/osrelease'
echo "--- the kernel outside:"; cat /proc/sys/kernel/osrelease
EOF
bash linux_ns.sh
```

- A normal user has **no capabilities**. Root in a Docker container keeps 14 by default (the list shown), still more than most apps need.
- Inside a new **user + network namespace** the process is "root" (uid 0, every capability bit set) but sees only a loopback interface: powerful inside its bubble, powerless outside it. That is rootless containers in one line.
- The **kernel version is the same** inside and out: there is one kernel.

## 2. securityContext, translated

| Pod setting | Linux feature it controls |
| --- | --- |
| `runAsNonRoot: true`, `runAsUser: 10001` | the process user ID |
| `allowPrivilegeEscalation: false` | the no_new_privs flag (setuid binaries cannot gain root) |
| `capabilities: {drop: ["ALL"], add: ["NET_BIND_SERVICE"]}` | the capability sets |
| `seccompProfile: {type: RuntimeDefault}` | the runtime's seccomp filter |
| `readOnlyRootFilesystem: true` | a read-only mount |
| `privileged: true` (avoid) | almost all of the above switched off, plus host devices |
| `hostNetwork`, `hostPID`, `hostPath` (avoid) | sharing the node's namespaces or files |

Pod Security Admission's **restricted** profile enforces most of the safe side for you ([Kubernetes security](#kubernetes-17), [policy as code](#secops-9)).

## 3. The layers of cluster security

1. **Data at rest:** Secrets, not ConfigMaps, for sensitive values; **encryption at rest** for etcd; better, an external secret store, with RBAC limiting who can read Secrets.
2. **Network:** default-deny **NetworkPolicies**; CNI plugins such as Cilium enforce them by identity with eBPF instead of long iptables lists.
3. **Traffic:** TLS at the ingress, **mTLS** between services (a service mesh) so tokens are not readable on the wire.
4. **Identity and access:** SSO for humans with short-lived certificates instead of long-lived kubeconfigs; workload identity for pods; least-privilege RBAC.
5. **Runtime and audit:** detect odd behaviour (Falco: a shell in a container, an unexpected outbound connection), record interactive sessions, and keep the API audit log.

**On AI helpers:** large language models give good general Kubernetes hardening advice but also confident, wrong details (fields that do not exist, policies that would not have the effect claimed). Test every suggestion on a cluster before trusting it. AI agents are also good at offensive testing of clusters, which is a reason to harden first; and never let an agent run unconstrained on a laptop that holds cluster or cloud credentials ([AI security](#aisec-4)).

## Common misconceptions

- "Containers are as isolated as virtual machines." They share the host kernel; use sandboxed runtimes (gVisor, Kata) or VMs when you need a stronger boundary.
- "Root inside a container is harmless." With extra capabilities, host mounts or privileged mode it is close to root on the node.
- "A Kubernetes Secret is encrypted." By default it is base64 in etcd; enable encryption at rest and restrict access.

## Practice (answers below)

1. Run `grep Seccomp /proc/self/status` in a container started with the default runtime profile. What value do you expect, and what does it mean?
2. Write the securityContext for a web container that must listen on port 80 and needs nothing else.
3. Why is `hostPath: /` in a pod as bad as `privileged: true` in practice?

:::recap
- A container is a **process** using **namespaces, cgroups, capabilities and seccomp** on a **shared kernel**.
- securityContext fields map directly to those features; use the **restricted** profile.
- Layers: **data, network, traffic, identity, runtime and audit**.
- Test AI-suggested security changes; never run agents unconstrained near cluster credentials.
:::

:::note Answers
1. `Seccomp: 2`, meaning a seccomp filter is active (mode 2 = filter); 0 means no filtering. 2. `runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true`, `seccompProfile: {type: RuntimeDefault}`, `capabilities: {drop: ["ALL"], add: ["NET_BIND_SERVICE"]}` (or listen on 8080 and drop everything). 3. The container can read and change the node's files, including kubelet credentials and container runtime sockets, so it can take over the node.
:::

```quiz
? What do Linux namespaces control?
+ What a process can see (processes, network, mounts, users)
- How much CPU it gets
- Which system calls it may make
- Its file permissions
! cgroups limit resources; seccomp filters syscalls.

? Which setting drops root's extra powers in a container?
+ capabilities: drop ALL
- replicas: 1
- imagePullPolicy: Always
- hostNetwork: true
! Add back only what is needed.

? Why can one kernel bug affect every container on a node?
+ All containers share the host kernel
- Containers share one process
- They share one IP address
- They use the same image
! That is the key difference from virtual machines.
```
