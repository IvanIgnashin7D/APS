from classes.request import Request


class Source:
    def __init__(self, source_id: int):
        self.source_id = source_id
        self.req_counter = 0

    def generate_request(self, current_time: float) -> Request:
        self.req_counter += 1
        return Request(self.source_id, self.req_counter, current_time)
