from classes.request import Request


class Device:
    def __init__(self, device_id: int):
        self.device_id = device_id
        self.is_busy = False
        self.current_req: Request | None = None
        self.dispatcher_get = None  # Устанавливается позже при инициализации

    def set_dispatcher(self, dispatcher):
        self.dispatcher_get = dispatcher

    def process(self, req: Request):
        self.is_busy = True
        self.current_req = req

    def free(self):
        self.is_busy = False
        finished_req = self.current_req
        self.current_req = None
        # Оповещаем диспетчер выборки о том, что прибор освободился
        if self.dispatcher_get:
            self.dispatcher_get.on_device_freed(self.device_id, finished_req)
