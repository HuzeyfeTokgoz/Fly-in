from map_parser import build, MapParser
from collections import deque
import sys

class Simulation:
    def __init__(self, data: MapParser):
        self.nb_drones = data.nb_drones
        self.start = data.start
        self.end = data.end
        self.hubs = data.hubs
        self.connections = data.connections

        self.node_res: dict[tuple[str, int], int] = {}
        self.edge_res: dict[tuple[str, str, int], int] = {}

        self.graph: dict[str, list[dict]] = self._build_graph()

    def _build_graph(self) -> dict[str, list[dict]]:
        graph: dict[str, list[dict]] = {}

        all_hubs = [self.start, self.end] + list(self.hubs.values())
        for hub in all_hubs:
            graph[hub.name] = []

        for conn in self.connections:
            graph[conn.name1].append({
                "neig": conn.name2,
                "capacity": conn.max_link_capacity
            })
            
            graph[conn.name2].append({
                "neig": conn.name1,
                "capacity": conn.max_link_capacity
            })

        return graph

    def run(self) -> None:
        start_node = self.start.name
        end_node = self.end.name

        #(Mevcut_Düğüm, Mevcut_Tur, İzlenen_Yol)
        queue = deque([(start_node, 0, [start_node])])
        visited = {(start_node, 0)}

        while queue:
            current, current_turn, path = queue.popleft()

            if current == end_node:
                print(f"path found {path}")
                return

            for neig_data in self.graph[current]:
                neig_name = neig_data["neig"]
                link_capacity = neig_data["capacity"]

                if neig_name in self.hubs:
                    target_hub = self.hubs[neig_name]
                    zone_type = target_hub.zone.value
                    hub_capacity = target_hub.max_drones
                else:
                    zone_type = "normal"
                    hub_capacity = float('inf')

                if zone_type == "blocked":
                    continue

                turn_value = 1
                if zone_type == "restricted":
                    turn_value == 2
                next_turn = current_turn + turn_value

                if (neig_name, next_turn) not in visited:
                    visited.add(neig_name, next_turn)
                    queue.append((neig_name, next_turn, path + [neig_name]))
        print (visited)
        return visited

def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python3 fly_in.py <map_file>")
        sys.exit(1)

    try:
        parsed_data = build(sys.argv[1])

        sim = Simulation(parsed_data)

        sim.run()
    except Exception as e:
        print("Error:", e)
        sys.exit(1)


if __name__ == "__main__":
    main()