import csv
import io
from models.attendance_model import AttendanceModel
from utils.security import sanitize_csv_cell


class ReportService:
    @staticmethod
    async def generate_csv(date_filter=None, tenant_id: str = "default"):
        records = await AttendanceModel.get_all_attendance(date_filter, tenant_id=tenant_id)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Date', 'Time', 'Status', 'Late Duration', 'Confidence', 'Employee Name', 'Employee Code'])

        for r in records:
            writer.writerow([
                r['id'],
                sanitize_csv_cell(r['date']),
                sanitize_csv_cell(r['time']),
                sanitize_csv_cell(r['status']),
                sanitize_csv_cell(r['late_duration'] or ''),
                r['confidence'],
                sanitize_csv_cell(r['name']),
                sanitize_csv_cell(r['employee_code']),
            ])

        return output.getvalue()
