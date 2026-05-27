import asyncio
import json
import random
import logging
from typing import List, Dict, Optional
from pydantic import BaseModel, ValidationError
from openai import OpenAI, APIError, APIConnectionError
import os

logger = logging.getLogger(__name__)

class SystemState(BaseModel):
    nodes: List[dict]
    history: List[dict] = []
    tick: int = 0

class ChaosEngine:
    def __init__(self, cluster):
        self.cluster = cluster

    def tick(self) -> Dict:
        """Inject random chaos event into cluster"""
        try:
            node = random.choice(list(self.cluster.nodes.values()))
            event = random.choice([
                "latency_spike",
                "packet_loss",
                "cpu_burst",
                "random_failure"
            ])

            if event == "latency_spike":
                node.latency_ms += random.randint(50, 200)
            elif event == "packet_loss":
                node.load += 0.3
            elif event == "cpu_burst":
                node.load = min(1.0, node.load + 0.5)
            elif event == "random_failure":
                node.status = "failed"

            return {
                "type": "chaos_event",
                "event": event,
                "node_id": node.id
            }
        except Exception as e:
            logger.error(f"ChaosEngine tick failed: {e}")
            return {
                "type": "chaos_event",
                "event": "error",
                "error": str(e)
            }

class AttackerAgent:
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4-mini"):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not set")
        self.client = OpenAI(api_key=self.api_key)
        self.model = model

    def act(self, state: Dict) -> Dict:
        """LLM-based attack action"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": """You are an ATTACKER in a distributed systems war game.

Goal:
- maximize system instability
- cause cascading failures
- exploit high latency nodes

Return STRICT JSON (valid JSON only, no markdown):
{"action": "inject_latency|inject_failure|overload", "target_node": "node-x", "value": 100}"""
                    },
                    {
                        "role": "user",
                        "content": json.dumps(state)
                    }
                ],
                temperature=0.7,
                timeout=5
            )

            content = response.choices[0].message.content.strip()
            # Remove markdown code blocks if present
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            action = json.loads(content)
            
            # Validate action structure
            if not all(k in action for k in ["action", "target_node", "value"]):
                logger.warning(f"Invalid action structure: {action}")
                return {"action": "noop", "target_node": "none", "value": 0}
            
            return action

        except (APIError, APIConnectionError) as e:
            logger.error(f"AttackerAgent API error: {e}")
            return {"action": "noop", "target_node": "none", "value": 0}
        except json.JSONDecodeError as e:
            logger.error(f"AttackerAgent JSON parse error: {e}")
            return {"action": "noop", "target_node": "none", "value": 0}
        except Exception as e:
            logger.error(f"AttackerAgent unexpected error: {e}")
            return {"action": "noop", "target_node": "none", "value": 0}

class DefenderAgent:
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4-mini"):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not set")
        self.client = OpenAI(api_key=self.api_key)
        self.model = model

    def act(self, state: Dict) -> Dict:
        """LLM-based defense action"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a DEFENDER SRE agent.

Goal:
- stabilize system
- heal failing nodes
- reduce latency
- prevent cascading failures

Return STRICT JSON (valid JSON only, no markdown):
{"action": "heal|throttle|redistribute", "target_node": "node-x", "value": 100}"""
                    },
                    {
                        "role": "user",
                        "content": json.dumps(state)
                    }
                ],
                timeout=5
            )

            content = response.choices[0].message.content.strip()
            if content.startswith("```"):
                content = content.split("```")[1]
                if content.startswith("json"):
                    content = content[4:]
            
            action = json.loads(content)
            
            if not all(k in action for k in ["action", "target_node", "value"]):
                logger.warning(f"Invalid action structure: {action}")
                return {"action": "noop", "target_node": "none", "value": 0}
            
            return action

        except (APIError, APIConnectionError) as e:
            logger.error(f"DefenderAgent API error: {e}")
            return {"action": "noop", "target_node": "none", "value": 0}
        except json.JSONDecodeError as e:
            logger.error(f"DefenderAgent JSON parse error: {e}")
            return {"action": "noop", "target_node": "none", "value": 0}
        except Exception as e:
            logger.error(f"DefenderAgent unexpected error: {e}")
            return {"action": "noop", "target_node": "none", "value": 0}

class ExecutionEngine:
    def __init__(self, cluster):
        self.cluster = cluster

    def apply(self, action: Dict, agent_type: str) -> Optional[object]:
        """Apply action to cluster"""
        try:
            target_node = action.get("target_node")
            if target_node not in self.cluster.nodes:
                logger.warning(f"Target node {target_node} not found")
                return None

            node = self.cluster.nodes[target_node]
            action_type = action.get("action")
            value = action.get("value", 0)

            if action_type == "inject_latency":
                node.latency_ms += min(value, 500)  # Cap at 500ms
            elif action_type == "inject_failure":
                node.status = "failed"
            elif action_type == "heal":
                node.status = "healthy"
                node.latency_ms = max(20, node.latency_ms - 100)
            elif action_type == "overload":
                node.load = min(1.0, node.load + value)
            elif action_type == "throttle":
                node.load = max(0.1, node.load - value)
            # "noop" - do nothing

            return node

        except Exception as e:
            logger.error(f"ExecutionEngine error: {e}")
            return None

class RCAGraph:
    def __init__(self, max_edges: int = 10000):
        self.edges = []
        self.max_edges = max_edges

    def record(self, event_a: Dict, event_b: Dict) -> None:
        """Record causal relationship"""
        try:
            if len(self.edges) >= self.max_edges:
                self.edges.pop(0)  # FIFO eviction
            
            self.edges.append({
                "cause": event_a,
                "effect": event_b
            })
        except Exception as e:
            logger.error(f"RCAGraph record error: {e}")

    def analyze(self) -> Dict:
        """Analyze root causes"""
        try:
            chains = {}
            for e in self.edges:
                cause_type = e.get("cause", {}).get("type", "unknown")
                chains[cause_type] = chains.get(cause_type, 0) + 1

            sorted_causes = sorted(
                chains.items(),
                key=lambda x: x[1],
                reverse=True
            )

            return {
                "most_common_root_causes": sorted_causes,
                "total_edges": len(self.edges)
            }
        except Exception as e:
            logger.error(f"RCAGraph analyze error: {e}")
            return {"error": str(e)}

class WarOrchestrator:
    def __init__(self, cluster, chaos, attacker, defender, exec_engine, rca, bus):
        self.cluster = cluster
        self.chaos = chaos
        self.attacker = attacker
        self.defender = defender
        self.exec = exec_engine
        self.rca = rca
        self.bus = bus
        self.tick = 0
        self.running = False
        self.max_ticks = None  # Set to limit runs

    async def run(self, max_ticks: Optional[int] = None):
        """Main orchestration loop"""
        self.running = True
        self.max_ticks = max_ticks
        
        try:
            while self.running and (self.max_ticks is None or self.tick < self.max_ticks):
                state = {
                    "nodes": [n.model_dump() for n in self.cluster.get_state()],
                    "tick": self.tick
                }

                chaos_event = self.chaos.tick()
                attacker_action = self.attacker.act(state)
                defender_action = self.defender.act(state)

                self.exec.apply(attacker_action, "attacker")
                self.exec.apply(defender_action, "defender")

                self.rca.record(chaos_event, attacker_action)

                await self.bus.broadcast({
                    "type": "war_tick",
                    "tick": self.tick,
                    "chaos": chaos_event,
                    "attacker": attacker_action,
                    "defender": defender_action,
                    "nodes": [n.model_dump() for n in self.cluster.get_state()],
                    "rca": self.rca.analyze()
                })

                self.tick += 1
                await asyncio.sleep(2)

        except Exception as e:
            logger.error(f"WarOrchestrator crashed: {e}")
            self.running = False
        finally:
            logger.info(f"WarOrchestrator stopped at tick {self.tick}")

    async def stop(self):
        """Graceful shutdown"""
        self.running = False
        logger.info("WarOrchestrator stopping...")
        await asyncio.sleep(1)
