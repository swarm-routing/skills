# AGENTS.md (fixture: swarm-routing/ara)

ARA for ns-3: the contrib module is `ns3/ara/`.

## Build & verify

```bash
bash tools/ci/run-examples.sh   # as CI, in the ns-3 image: needs an ns-3 build
```

CI builds the module and runs its example, then ns-3's own example in a build
without contrib modules (the stock step), on each supported ns-3 version.
