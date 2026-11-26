from classes.buffer import Buffer
from classes.request import Request


class DispatcherPut:
    def __init__(self, buffer: Buffer, system):
        self.buffer = buffer
        self.system = system

    def process_new_request(self, req: Request) -> str:
        if not self.buffer.is_full():
            idx = self.buffer.insert_at_first_free_spot(req)
            return f"Заявка {req} сохранена в ячейку #{idx + 1} (Д1ОЗ3)."
        else:
            occupied = [r for r in self.buffer.queue if r is not None]
            max_source_in_buf = max(r.get_source_id() for r in occupied)

            if req.get_source_id() >= max_source_in_buf:
                self.system.dropped_counters[req.get_source_id() - 1] += 1
                return f"Буфер полон! Отказ новой заявке {req} (худший приоритет)."
            else:
                dropped_req, _ = self.buffer.remove_lowest_priority_request()
                self.system.dropped_counters[dropped_req.get_source_id() - 1] += 1
                idx = self.buffer.insert_at_first_free_spot(req)
                return f"Буфер полон! Заявка {req} выбила {dropped_req} и заняла ячейку #{idx + 1} (Д1ОО2)."
