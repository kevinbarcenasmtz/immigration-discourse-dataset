#!/bin/bash
# Sets your R2 credentials for this terminal session only.
# Usage: source setup_r2.sh

read -p "R2 account ID: " R2_ACCOUNT_ID
read -p "R2 access key ID: " R2_ACCESS_KEY_ID
read -s -p "R2 secret access key: " R2_SECRET_ACCESS_KEY
echo

export R2_ACCOUNT_ID R2_ACCESS_KEY_ID R2_SECRET_ACCESS_KEY
echo "R2 credentials set until you close this terminal."
