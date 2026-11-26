class Request:
    def __init__(self, source_id: int, req_number: int, gen_time: float):
        self.source_id = source_id
        self.req_number = req_number
        self.gen_time = gen_time

        self.service_start_time: float | None = None
        self.end_time: float | None = None

    def get_source_id(self) -> int:
        return self.source_id

    def get_generation_time(self) -> float:
        return self.gen_time

    def get_wait_time(self) -> float:
        if self.service_start_time is not None:
            return self.service_start_time - self.gen_time
        return 0.0

    def get_service_time(self) -> float:
        if self.end_time is not None and self.service_start_time is not None:
            return self.end_time - self.service_start_time
        return 0.0

    def __repr__(self):
        return f"И{self.source_id}.{self.req_number}"
