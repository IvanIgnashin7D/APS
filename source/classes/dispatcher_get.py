from classes.buffer import Buffer
from classes.device import Device


class DispatcherGet:
    def __init__(self, buffer: Buffer, devices: list[Device], system):
        self.buffer = buffer
        self.devices = devices
        self.system = system
        self.device_pointer = 0
        self.active_package_source: int | None = None

    def get_next_device_by_ring(self) -> Device | None:
        """Д2П2: Поиск свободного прибора по кольцу."""
        num_devices = len(self.devices)
        for offset in range(num_devices):
            idx = (self.device_pointer + offset) % num_devices
            if not self.devices[idx].is_busy:
                self.device_pointer = (idx + 1) % num_devices
                return self.devices[idx]
        return None

    def _determine_active_package(self):
        """Д2Б5: Определяет приоритетный источник для пакета."""
        if self.buffer.is_empty():
            self.active_package_source = None
            return

        available_sources = self.buffer.get_available_sources()

        # Если активный пакет пуст или его источника больше нет в буфере
        if self.active_package_source not in available_sources:
            # Берем новый с наименьшим номером (высший приоритет)
            self.active_package_source = available_sources[0]

    def on_device_freed(self, freed_device_id: int, finished_req):
        """Вызывается прибором при завершении обслуживания."""
        log_msg = f"Прибор П{freed_device_id + 1} завершил обработку {finished_req}. "

        if self.buffer.is_empty():
            self.system.last_action_desc = log_msg + "Буфер пуст, ожидание."
            return

        self._determine_active_package()

        req, buf_idx = self.buffer.extract_oldest_from_package(
            self.active_package_source
        )

        if req:
            device = self.devices[freed_device_id]  # Отдаем тому же прибору
            device.process(req)
            self.system.schedule_device_release(device.device_id)
            self.system.last_action_desc = (
                log_msg
                + f"Взята заявка {req} из ячейки #{buf_idx + 1} (Пакет И{self.active_package_source})."
            )
