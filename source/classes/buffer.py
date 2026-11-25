from classes.request import Request


class Buffer:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.queue: list[Request | None] = [None] * capacity

    def is_full(self) -> bool:
        return all(req is not None for req in self.queue)

    def is_empty(self) -> bool:
        return all(req is None for req in self.queue)

    def insert_at_first_free_spot(self, req: Request) -> int | None:
        """Д1ОЗ3: Постановка на первое свободное место без сдвига."""
        for i in range(self.capacity):
            if self.queue[i] is None:
                self.queue[i] = req
                return i
        return None

    def remove_lowest_priority_request(self) -> tuple[Request | None, int]:
        """Д1ОО2: Удаление самой старой заявки с худшим (наибольшим) приоритетом."""
        occupied = [i for i, r in enumerate(self.queue) if r is not None]
        if not occupied:
            return None, -1

        # Худший приоритет = максимальный номер источника
        max_source = max(self.queue[i].get_source_id() for i in occupied)

        # Ищем заявки с этим приоритетом
        candidates = [
            i for i in occupied if self.queue[i].get_source_id() == max_source
        ]

        # Среди них выбираем самую старую
        evict_idx = min(candidates, key=lambda i: self.queue[i].get_generation_time())
        dropped_req = self.queue[evict_idx]

        self.queue[evict_idx] = None
        return dropped_req, evict_idx

    def get_available_sources(self) -> list[int]:
        """Возвращает отсортированный список ID источников, чьи заявки есть в буфере."""
        sources = {req.get_source_id() for req in self.queue if req is not None}
        return sorted(list(sources))

    def extract_oldest_from_package(self, source_id: int) -> tuple[Request | None, int]:
        """Извлекает самую старую заявку для конкретного источника."""
        candidates = [
            i
            for i, req in enumerate(self.queue)
            if req is not None and req.get_source_id() == source_id
        ]
        if not candidates:
            return None, -1

        chosen_idx = min(candidates, key=lambda i: self.queue[i].get_generation_time())
        chosen_req = self.queue[chosen_idx]
        self.queue[chosen_idx] = None
        return chosen_req, chosen_idx
