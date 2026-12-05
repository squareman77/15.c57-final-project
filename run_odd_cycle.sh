#!/bin/bash
#SBATCH -J odd_cycle
#SBATCH -p mit_normal
#SBATCH --exclude=node[1620-1625],node[2502-2513],node[2704-2705]
#SBATCH -c 1
#SBATCH --mem=16G
#SBATCH -t 12:00:00
#SBATCH -o slurm_logs/%x_%j.out

# The two odd-cycle experiments on Max-Cut (Biq Mac and MIPLIB instances): end-to-end benchmark (156 runs of up
# to 600 s), then replay on identical root LP points. Download the instances first, on the login node, with the
# fetch-biqmac and fetch-miplib commands at the top of configs/odd_cycle_maxcut.toml.
cd ~/15.c57-final-project
echo "node=$(hostname) cpu=$(lscpu | grep 'Model name' | sed 's/.*: *//')"
.venv/bin/python -u run.py bench configs/odd_cycle_maxcut.toml
echo "bench exit=$?"
.venv/bin/python -u run.py replay configs/odd_cycle_maxcut.toml --repeats 2 \
    --strategies backend+odd_cycle_classical backend+odd_cycle_two_case two_case_no_flips
echo "replay exit=$?"
