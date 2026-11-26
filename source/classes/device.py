from classes.request import Request


class Device:
    def __init__(self, device_id: int):
        self.device_id = device_id
        self.is_busy = False
        self.current_req: Request | None = None
        self.dispatcher_get = None

        self.total_busy_time = 0.0
        self.busy_start_time = 0.0

    def set_dispatcher(self, dispatcher):
        self.dispatcher_get = dispatcher

    def process(self, req: Request, current_time: float):
        self.is_busy = True
        self.current_req = req
        self.busy_start_time = current_time
        if req.service_start_time is None:
            req.service_start_time = current_time

    def free(self, current_time: float):
        self.is_busy = False
        self.total_busy_time += current_time - self.busy_start_time

        finished_req = self.current_req
        if finished_req:
            finished_req.end_time = current_time

        self.current_req = None
        if self.dispatcher_get:
            self.dispatcher_get.on_device_freed(
                self.device_id, finished_req, current_time
            )
