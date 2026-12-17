#!/bin/bash
# cloud-init user-data for the gpubox: authorize firo's gpubox SSH public key for ubuntu.
install -d -m 700 -o ubuntu -g ubuntu /home/ubuntu/.ssh
echo 'ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIBrkCHLxkY2J3fC6ekDfo9Cu+is0doJx1NzDyHlb0Wlk firo-to-gpubox' >> /home/ubuntu/.ssh/authorized_keys
chown ubuntu:ubuntu /home/ubuntu/.ssh/authorized_keys; chmod 600 /home/ubuntu/.ssh/authorized_keys
