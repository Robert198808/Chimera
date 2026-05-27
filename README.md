# AI Chaos War Game - Attacker vs Defender

## 🎮 Overview

This is a turn-based orchestration system simulating a war between:
- **ATTACKER AI** - Maximizes system instability & cascading failures
- **DEFENDER AI** - Stabilizes the system & heals failing nodes
- **CHAOS ENGINE** - Injects random faults (latency, packet loss, CPU spikes, failures)

## 🏗️ Architecture

```
┌────────────────────────────┐
│      ORCHESTRATOR           │
│  (turn-based control loop)  │
└───────────┬────────────────┘
            │
┌───────────┼────────────────┐
│           │                │
v           v                v
ATTACKER   DEFENDER    CHAOS ENGINE
(LLM)      (LLM)       (Random)
            │
            v
    NODE CLUSTER
            │
            v
    RCA GRAPH ENGINE
```

## 🔧 Components

### 1. **ChaosEngine**
Injects random events:
- Latency spikes (50-200ms)
- Packet loss (0.3 load increase)
- CPU bursts (0.5 load increase)
- Random node failures

### 2. **AttackerAgent** (LLM-powered)
Goal: Maximize system instability

Actions:
- `inject_latency` - Add latency to target node
- `inject_failure` - Fail target node
- `overload` - Increase load on target node

### 3. **DefenderAgent** (LLM-powered)
Goal: Stabilize and heal the system

Actions:
- `heal` - Recover failed node, reduce latency
- `throttle` - Reduce load on node
- `redistribute` - (extensible)

### 4. **ExecutionEngine**
Applies actions to cluster state with safety bounds:
- Latency capped at 500ms
- Load capped at 1.0
- All operations validated

### 5. **RCAGraph**
Root Cause Analysis - Records causal chains
- Tracks cause → effect relationships
- FIFO eviction (max 10,000 edges)
- Analyzes most common root causes

### 6. **WarOrchestrator**
Main control loop that orchestrates the battle
- Turn-based execution (Chaos → Attacker → Defender)
- WebSocket broadcast of events
- Graceful shutdown support

## 🚀 Usage

### Setup
```bash
pip install openai pydantic
export OPENAI_API_KEY="your-key-here"
```

### Running
```python
import asyncio
from orchestrator import (
    WarOrchestrator, ChaosEngine, AttackerAgent, DefenderAgent,
    ExecutionEngine, RCAGraph
)

# Initialize components
cluster = YourClusterImplementation()  # Must have .nodes dict
chaos = ChaosEngine(cluster)
attacker = AttackerAgent()
defender = DefenderAgent()
exec_engine = ExecutionEngine(cluster)
rca = RCAGraph(max_edges=10000)
bus = YourEventBus()  # Must have .broadcast() method

# Create orchestrator
orch = WarOrchestrator(cluster, chaos, attacker, defender, exec_engine, rca, bus)

# Run for 100 ticks
await orch.run(max_ticks=100)

# Or run indefinitely and stop manually
await orch.run()
# Later...
await orch.stop()
```

## 🔍 Error Handling

✅ **Robust Error Handling:**
- LLM API timeouts & connection errors → fallback to `noop`
- JSON parse errors → safe default action
- Missing nodes → validation before execution
- Unbounded values → capped with min/max
- Memory leaks → RCAGraph with FIFO eviction

## 📊 Monitoring

### WebSocket Events
```json
{
  "type": "war_tick",
  "tick": 42,
  "chaos": {"type": "chaos_event", "event": "latency_spike"},
  "attacker": {"action": "inject_latency", "target_node": "node-3", "value": 100},
  "defender": {"action": "heal", "target_node": "node-5", "value": 50},
  "nodes": [...],
  "rca": {"most_common_root_causes": [...], "total_edges": 156}
}
```

### React Hook
```typescript
const { nodes, log, rca } = useWarWS();
```

## 🐛 Bug Fixes Applied

| Issue | Fix |
|-------|-----|
| JSON parsing markdown | Strip markdown code blocks |
| LLM API failures | APIError, APIConnectionError handling |
| Missing node validation | Check before applying actions |
| Memory leaks | RCAGraph FIFO eviction |
| No graceful shutdown | `stop()` method with running flag |
| Unbounded values | Capped with min/max bounds |
| Sparse logging | Comprehensive error logging |

## 🎯 Next Steps

- [ ] Add metrics collection (Prometheus)
- [ ] Implement visualization dashboard
- [ ] Add attack strategy variants
- [ ] Implement defense strategy variants
- [ ] Add ML-based reward system for agents
- [ ] Support multi-region orchestration
- [ ] Add chaos scenario playbooks

## 📝 License

MIT
