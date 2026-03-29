import csv
import io
from models.attendance_model import AttendanceModel

class ReportService:
    @staticmethod
    async def generate_csv(date_filter=None):
        records = await AttendanceModel.get_all_attendance(date_filter)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['ID', 'Date', 'Time', 'Status', 'Late Duration', 'Confidence', 'Employee Name', 'Employee Code'])
        
        for r in records:
            writer.writerow([
                r['id'], r['date'], r['time'], r['status'], 
                r['late_duration'] or '', r['confidence'], r['name'], r['employee_code']
            ])
            
        return output.getvalue()
