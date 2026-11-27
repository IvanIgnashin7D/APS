import math
import random

from classes.buffer import Buffer
from classes.device import Device
from classes.dispatcher_get import DispatcherGet
from classes.dispatcher_put import DispatcherPut
from classes.source import Source


class SystemModel:
    def __init__(
        self,
        num_sources=3,
        num_devices=3,
        buffer_size=5,
        gen_min=1.0,
        gen_max=3.0,
        service_rate=0.8,
    ):
        self.num_sources = num_sources
        self.num_devices = num_devices
        self.buffer_size = buffer_size
        self.source_intervals = [(gen_min, gen_max)] * num_sources
        self.device_rates = [service_rate] * num_devices
        self.reset()

    def reset(self):
        self.current_time = 0.0
        self.dropped_counters = [0] * self.num_sources
        self.completed_requests = []
        self.stop_generation = False

        self.sources = [Source(i + 1) for i in range(self.num_sources)]
        self.buffer = Buffer(self.buffer_size)
        self.devices = [Device(i) for i in range(self.num_devices)]

        self.dispatcher_put = DispatcherPut(self.buffer, self)
        self.dispatcher_get = DispatcherGet(self.buffer, self.devices, self)
        for device in self.devices:
            device.set_dispatcher(self.dispatcher_get)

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

        if min_src_time <= min_dev_time and not self.stop_generation:
            return ("SOURCE", min_src_idx, min_src_time)
        return ("DEVICE", min_dev_idx, min_dev_time)

    def schedule_device_release(self, device_id: int):
        serv_time = self.gen_exp(self.device_rates[device_id])
        self.device_release_times[device_id] = self.current_time + serv_time

    def step(self, silent: bool = False) -> bool:
        event_type, event_idx, event_time = self.get_earliest_event()

        if event_time == float("inf"):
            return False

        self.current_time = event_time

        if event_type == "SOURCE" and not self.stop_generation:
            src = self.sources[event_idx]
            new_req = src.generate_request(self.current_time)

            self.next_gen_times[event_idx] = self.current_time + self.gen_uniform(
                *self.source_intervals[event_idx]
            )

            free_dev = self.dispatcher_get.get_next_device_by_ring()
            if free_dev is not None:
                free_dev.process(new_req, self.current_time)
                self.schedule_device_release(free_dev.device_id)
                if not silent:
                    self.last_action_desc = (
                        f"[{self.current_time:.3f}] Сгенерирована {new_req}. "
                        f"Назначена на П{free_dev.device_id + 1}."
                    )
            else:
                msg = self.dispatcher_put.process_new_request(new_req)
                if not silent:
                    self.last_action_desc = (
                        f"[{self.current_time:.3f}] Все приборы заняты. " + msg
                    )

        elif event_type == "DEVICE":
            device = self.devices[event_idx]
            self.device_release_times[event_idx] = float("inf")
            device.free(self.current_time)

        return True

    def run_auto(self) -> dict:
        """Автоматический режим (ОР1) с пристрелкой количества реализаций."""
        self.reset()
        t_alpha = 1.643
        delta = 0.1
        max_n = 25000
        target_n = 100
        prev_p = None

        while True:
            while sum(src.req_counter for src in self.sources) < target_n:
                self.step(silent=True)

            total_gen = sum(src.req_counter for src in self.sources)
            total_dropped = sum(self.dropped_counters)
            p = total_dropped / total_gen if total_gen > 0 else 0.0

            if p > 0:
                calc_n = min(int((t_alpha**2 * (1.0 - p)) / (p * delta**2)), max_n)
            else:
                calc_n = 5000

            converged = (
                prev_p is not None and prev_p > 0 and abs(p - prev_p) < delta * prev_p
            )

            if total_gen >= calc_n or total_gen >= max_n or converged:
                self.stop_generation = True
                break

            prev_p = p
            target_n = max(calc_n, total_gen + 100)

        while self.step(silent=True):
            print()

        return self.calculate_statistics()

    def calculate_statistics(self) -> dict:
        stats = {
            "sources": [],
            "devices": [],
            "total_time": self.current_time,
            "total_gen": sum(s.req_counter for s in self.sources),
        }

        reqs_by_source = {i + 1: [] for i in range(self.num_sources)}
        for r in self.completed_requests:
            reqs_by_source[r.get_source_id()].append(r)

        for i in range(self.num_sources):
            reqs = reqs_by_source[i + 1]
            gen = self.sources[i].req_counter
            dropped = self.dropped_counters[i]
            p_otk = dropped / gen if gen > 0 else 0.0

            n_done = len(reqs)
            if n_done > 0:
                t_bp_list = [r.get_wait_time() for r in reqs]
                t_obsl_list = [r.get_service_time() for r in reqs]
                avg_t_bp = sum(t_bp_list) / n_done
                avg_t_obsl = sum(t_obsl_list) / n_done
                disp_bp = sum((t - avg_t_bp) ** 2 for t in t_bp_list) / n_done
                disp_obsl = sum((t - avg_t_obsl) ** 2 for t in t_obsl_list) / n_done
            else:
                avg_t_bp = avg_t_obsl = disp_bp = disp_obsl = 0.0

            stats["sources"].append(
                {
                    "id": i + 1,
                    "gen": gen,
                    "dropped": dropped,
                    "p_otk": p_otk,
                    "t_bp": avg_t_bp,
                    "t_obsl": avg_t_obsl,
                    "t_preb": avg_t_bp + avg_t_obsl,
                    "d_bp": disp_bp,
                    "d_obsl": disp_obsl,
                }
            )

        for i, dev in enumerate(self.devices):
            k_isp = (
                dev.total_busy_time / self.current_time
                if self.current_time > 0
                else 0.0
            )
            stats["devices"].append({"id": i + 1, "k_isp": k_isp})

        return stats
