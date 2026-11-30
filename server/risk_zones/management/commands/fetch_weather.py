from django.core.management.base import BaseCommand, CommandError

from risk_zones.weather import refresh_all_zones


class Command(BaseCommand):
    help = "Fetch current weather for every active risk zone and store its heat index (US-3.2)."

    def handle(self, *args, **options):
        updated, failed = refresh_all_zones()

        for zone in updated:
            self.stdout.write(
                f"{zone.name}: {zone.latest_temperature} C, "
                f"{zone.latest_humidity}% humidity, heat index {zone.latest_heat_index} C, "
                f"severity {zone.get_current_severity_display()}"
            )
        for zone, message in failed:
            self.stderr.write(f"{zone.name}: update failed ({message}); keeping the last reading.")

        self.stdout.write(f"Weather updated for {len(updated)} zone(s), {len(failed)} failed.")
        if failed and not updated:
            # Lets a scheduler (cron, Render, GitHub Actions) see that the whole run failed.
            raise CommandError("No zone could be updated.")
