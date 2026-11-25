import math
import random

from classes.buffer import Buffer
from classes.device import Device
from classes.dispatcher_get import DispatcherGet
from classes.dispatcher_put import DispatcherPut
from classes.source import Source


class SystemModel:
    def __init__(self, num_sources=3, num_devices=3, buffer_size=5):
        self.num_sources = num_sources
        self.num_devices = num_devices
        self.buffer_size = buffer_size
        self.source_intervals = [(1.0, 3.0)] * num_sources
        self.device_rates = [0.8] * num_devices
        self.reset()

    def reset(self):
        self.current_time = 0.0
        self.dropped_counters = [0] * self.num_sources

        self.sources = [Source(i + 1) for i in range(self.num_sources)]
        self.buffer = Buffer(self.buffer_size)
        self.devices = [Device(i) for i in range(self.num_devices)]

        self.dispatcher_put = DispatcherPut(self.buffer, self)
        self.dispatcher_get = DispatcherGet(self.buffer, self.devices, self)

        for device in self.devices:
            device.set_dispatcher(self.dispatcher_get)

        # Календарь событий
        self.next_gen_times = [
            self.current_time + self.gen_uniform(*self.source_intervals[i])
            for i in range(self.num_sources)
        ]
        self.device_release_times = [float("inf")] * self.num_devices
        self.last_action_desc = "Модель инициализирована."

    @staticmethod
    def gen_uniform(a: float, b: float) -> float:
        return random.uniform(a, b)

    @staticmethod
    def gen_exp(rate: float) -> float:
        u = max(random.random(), 1e-9)
        return -math.log(u) / rate

    def get_earliest_event(self):
        min_src_idx = min(range(self.num_sources), key=lambda i: self.next_gen_times[i])
        min_src_time = self.next_gen_times[min_src_idx]

        min_dev_idx = min(
            range(self.num_devices), key=lambda i: self.device_release_times[i]
        )
        min_dev_time = self.device_release_times[min_dev_idx]

        if min_src_time <= min_dev_time:
            return ("SOURCE", min_src_idx, min_src_time)
        return ("DEVICE", min_dev_idx, min_dev_time)

    def schedule_device_release(self, device_id: int):
        serv_time = self.gen_exp(self.device_rates[device_id])
        self.device_release_times[device_id] = self.current_time + serv_time

    def step(self):
        event_type, event_idx, event_time = self.get_earliest_event()
        self.current_time = event_time

        if event_type == "SOURCE":
            src = self.sources[event_idx]
            new_req = src.generate_request(self.current_time)

            # Планируем следующее поступление
            self.next_gen_times[event_idx] = self.current_time + self.gen_uniform(
                *self.source_intervals[event_idx]
            )

            # Проверяем свободные приборы
            free_dev = self.dispatcher_get.get_next_device_by_ring()
            if free_dev is not None:
                free_dev.process(new_req)
                self.schedule_device_release(free_dev.device_id)
                self.last_action_desc = f"[{self.current_time:.3f}] Сгенерирована {new_req}. Назначена на П{free_dev.device_id + 1}."
            else:
                # Передаем диспетчеру постановки для работы с буфером
                msg = self.dispatcher_put.process_new_request(new_req)
                self.last_action_desc = (
                    f"[{self.current_time:.3f}] Все приборы заняты. " + msg
                )

        elif event_type == "DEVICE":
            device = self.devices[event_idx]
            self.device_release_times[event_idx] = float("inf")
            # Прибор сам дернет dispatcher_get внутри своего метода free()
            device.free()
