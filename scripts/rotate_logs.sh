#!/bin/bash

# Log rotation script for OpenPenTest
# Rotates logs when they exceed 10MB and keeps last 5 rotations

LOG_DIR="/Users/saloaun/vulnerabilidades/logs"
MAX_SIZE_MB=10
MAX_BACKUPS=5

rotate_log() {
    local log_file="$1"
    local log_name=$(basename "$log_file")
    
    # Check if file exists and size
    if [ -f "$log_file" ]; then
        size=$(du -m "$log_file" | cut -f1)
        
        if [ "$size" -ge "$MAX_SIZE_MB" ]; then
            echo "Rotating $log_name (${size}MB)"
            
            # Rotate existing backups
            for i in $(seq $((MAX_BACKUPS - 1)) -1 1); do
                if [ -f "${log_file}.$i" ]; then
                    mv "${log_file}.$i" "${log_file}.$((i + 1))"
                fi
            done
            
            # Move current log to .1
            mv "$log_file" "${log_file}.1"
            
            # Create new empty log
            touch "$log_file"
            
            # Delete old backups beyond MAX_BACKUPS
            if [ -f "${log_file}.$((MAX_BACKUPS + 1))" ]; then
                rm "${log_file}.$((MAX_BACKUPS + 1))"
            fi
            
            echo "  ✓ Rotated to ${log_name}.1"
        fi
    fi
}

echo "OpenPenTest Log Rotation"
echo "========================"
echo ""

# Rotate each log file
for log in "$LOG_DIR"/*.log; do
    rotate_log "$log"
done

# Clean up very old logs (older than 30 days)
echo ""
echo "Cleaning logs older than 30 days..."
find "$LOG_DIR" -name "*.log.*" -mtime +30 -delete 2>/dev/null
echo "✓ Done"
