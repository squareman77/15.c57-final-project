#!/bin/bash
#SBATCH -J odd_cycle_rep
#SBATCH -p mit_normal,mit_preemptable
#SBATCH --requeue
#SBATCH -c 1
#SBATCH --mem=6G
#SBATCH -t 12:00:00
#SBATCH -o slurm_logs/%x_%j.out
cd ~/15.c57-final-project
echo "node=$(hostname) cpu=$(lscpu | grep 'Model name' | sed 's/.*: *//')"
.venv/bin/python -u run.py replay configs/odd_cycle_maxcut.toml --repeats 2 \
    --strategies backend+odd_cycle_classical backend+odd_cycle_two_case two_case_no_flips
echo "replay exit=$?"
