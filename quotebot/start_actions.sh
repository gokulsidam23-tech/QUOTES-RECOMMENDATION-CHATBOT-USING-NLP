#!/bin/bash
# Start Rasa Custom Action Server (only needed with full Rasa stack)
echo "Starting Rasa Action Server on port 5055..."
rasa run actions --port 5055
