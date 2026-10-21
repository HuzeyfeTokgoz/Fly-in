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

    def find_path(self) -> list[str]:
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
              
                current_edge_usage = self.edge_res.get((current, neig_name, current_turn), 0)
                target_node_usage = self.node_res.get((neig_name, next_turn), 0)

                is_edge_full = current_edge_usage >= link_capacity
                is_node_full = target_node_usage >= hub_capacity

                if is_edge_full or is_node_full:
                    current_node_next_usage = self.node_res.get((current, current_turn + 1), 0)
                    if current in self.hubs:
                        current_hub_capacity = self.hubs[current].max_drones
                    else:
                        current_hub_capacity = 1

                    if current == start_node or current_node_next_usage < current_hub_capacity:
                        if (current, current_turn + 1) not in visited:
                            visited.add((current, current_turn + 1))
                            queue.append((current, current_turn + 1, path + [current]))
                    continue

                if (neig_name, next_turn) not in visited:
                    visited.add(neig_name, next_turn)
                    queue.append((neig_name, next_turn, path + [neig_name]))
        print(visited)
        return []

    def book_path(self, path: list[str]) -> None:
        """Bulunan yolu rezervasyon tablosuna kaydeder."""
        for i in range(len(path) - 1):
            current = path[i]
            nxt = path[i + 1]
            turn = i 
            
            self.node_res[(nxt, turn + 1)] = self.node_res.get((nxt, turn + 1), 0) + 1
            
            if current != nxt:
                self.edge_res[(current, nxt, turn)] = self.edge_res.get((current, nxt, turn), 0) + 1
    
    def run(self) -> None:
        all_paths = []

        for i in range(self.nb_drones):
            drone_path = self.find_path()
            if drone_path:
                self.book_path(drone_path)
                all_paths.append(drone_path)
            else:
                print(f"Dron {i+1} için yol bulunamadı!")

        print(f"{self.nb_drones} dron için rotalar hesaplandı.")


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
