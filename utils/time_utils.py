from datetime import datetime

def is_late(current_time_str, office_time_str):
    """
    FR-6: Late Attendance Logic
    Time <= Office Time -> Present
    Time >= Office Time + 1 minute -> Late
    Returns (status, late_duration_str)
    """
    try:
        current_dt = datetime.strptime(current_time_str, '%H:%M:%S')
        office_dt = datetime.strptime(office_time_str, '%H:%M')
        
        # We need to compare just the times
        # If current time minute > office time minute, it's late.
        total_current_seconds = current_dt.hour * 3600 + current_dt.minute * 60 + current_dt.second
        total_office_seconds = office_dt.hour * 3600 + office_dt.minute * 60
        
        if total_current_seconds > total_office_seconds + 59:
            # Calculate late duration
            late_seconds = total_current_seconds - total_office_seconds
            hours = late_seconds // 3600
            minutes = (late_seconds % 3600) // 60
            
            parts = []
            if hours > 0:
                parts.append(f"{hours} hour{'s' if hours > 1 else ''}")
            if minutes > 0:
                parts.append(f"{minutes} minute{'s' if minutes > 1 else ''}")
                
            late_duration = " ".join(parts) if parts else "1 minute"
            return "Late", late_duration
        else:
            return "Present", None
    except ValueError:
        return "Present", None
