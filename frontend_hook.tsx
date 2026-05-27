import React, { useEffect, useState } from 'react';
import { View, ScrollView, Text } from 'react-native';

type WarEvent = {
  type: "war_tick";
  tick: number;
  chaos: any;
  attacker: any;
  defender: any;
  nodes: any[];
  rca: any;
};

export function useWarWS() {
  const [nodes, setNodes] = useState([]);
  const [log, setLog] = useState<string[]>([]);
  const [rca, setRca] = useState(null);

  useEffect(() => {
    const ws = new WebSocket("ws://.../ws/war");

    ws.onmessage = (e) => {
      const msg: WarEvent = JSON.parse(e.data);

      if (msg.type === "war_tick") {
        setNodes(msg.nodes);
        setRca(msg.rca);
        setLog((l) => [
          ...l,
          `T${msg.tick} chaos:${msg.chaos.event} attacker:${msg.attacker.action} defender:${msg.defender.action}`
        ]);
      }
    };

    ws.onerror = (e) => {
      console.error("WebSocket error:", e);
    };

    return () => ws.close();
  }, []);

  return { nodes, log, rca };
}

export function WarGameDashboard() {
  const { nodes, log, rca } = useWarWS();

  return (
    <View style={{ flex: 1, backgroundColor: "#0A0A0A" }}>
      {/* NODE GRID */}
      <View style={{ flexDirection: "row", flexWrap: "wrap" }}>
        {nodes.map((n: any) => (
          <View
            key={n.id}
            style={{
              width: "25%",
              padding: 6,
              borderColor: "#2E2E2E",
              borderWidth: 1
            }}
          >
            <View
              style={{
                backgroundColor:
                  n.status === "failed"
                    ? "#FF3B30"
                    : n.status === "degraded"
                    ? "#FFCC00"
                    : "#1C1C1C",
                padding: 8
              }}
            >
              <Text style={{ color: "#FFF", fontWeight: "bold" }}>
                {n.id}
              </Text>
              <Text style={{ color: "#AAA", fontSize: 12 }}>
                {n.latency_ms}ms
              </Text>
              <Text style={{ color: "#AAA", fontSize: 12 }}>
                Load: {(n.load * 100).toFixed(0)}%
              </Text>
            </View>
          </View>
        ))}
      </View>

      {/* WAR LOG */}
      <ScrollView style={{ flex: 1, padding: 10 }}>
        {log.map((l, i) => (
          <Text key={i} style={{ color: "#A1A1AA", fontSize: 12, marginBottom: 4 }}>
            {l}
          </Text>
        ))}
      </ScrollView>

      {/* RCA PANEL */}
      <View style={{ padding: 10, borderTopColor: "#2E2E2E", borderTopWidth: 1 }}>
        <Text style={{ color: "#34C759", fontWeight: "bold" }}>
          Root Cause Analysis:
        </Text>
        {rca && (
          <Text style={{ color: "#A1A1AA", fontSize: 12, marginTop: 4 }}>
            {JSON.stringify(rca.most_common_root_causes, null, 2)}
          </Text>
        )}
      </View>
    </View>
  );
}
