class Request:
    def __init__(self, source_id: int, req_number: int, gen_time: float):
        self.source_id = source_id
        self.req_number = req_number
        self.gen_time = gen_time

    def get_source_id(self) -> int:
        return self.source_id

    def get_generation_time(self) -> float:
        return self.gen_time

    def __repr__(self):
        return f"И{self.source_id}.{self.req_number}"
