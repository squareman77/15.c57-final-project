#!/bin/bash
#SBATCH -J odd_cycle_biq
#SBATCH -p mit_normal,mit_preemptable
#SBATCH --requeue
#SBATCH --array=0-1
#SBATCH -c 1
#SBATCH --mem=6G
#SBATCH -t 12:00:00
#SBATCH -o slurm_logs/%x_%a_%A.out

# configs/odd_cycle_maxcut.toml (Biq Mac + MIPLIB Max-Cut, 156 runs of up to 600 s) split over two
# jobs so that it fits the 12 h limit and the two Gurobi license seats.
# Task 0: the two cut-free arms. Task 1: the two odd-cycle arms. Resubmitting resumes.
ARMS=("backend backend_precrush" "backend+odd_cycle_classical backend+odd_cycle_two_case")
TAGS=(controls odd_cycle)
TAG=${TAGS[$SLURM_ARRAY_TASK_ID]}
cd ~/15.c57-final-project
OUT=results/by_strategy/_odd_cycle_$TAG
PREV=$(ls -d $OUT/odd_cycle_maxcut/2*/ 2>/dev/null | tail -1)
RESUME=""; [ -n "$PREV" ] && RESUME="--resume $PREV"
if [ -n "$PREV" ] && grep -q '"status": "error"' $PREV/runs.jsonl 2>/dev/null; then
    cp $PREV/runs.jsonl $PREV/runs.jsonl.bak.$SLURM_JOB_ID
    grep -v '"status": "error"' $PREV/runs.jsonl.bak.$SLURM_JOB_ID > $PREV/runs.jsonl
fi
echo "arms=${ARMS[$SLURM_ARRAY_TASK_ID]} node=$(hostname) cpu=$(lscpu | grep 'Model name' | sed 's/.*: *//') resume=$PREV"
.venv/bin/python -u run.py --results $OUT bench configs/odd_cycle_maxcut.toml --only ${ARMS[$SLURM_ARRAY_TASK_ID]} $RESUME
echo "bench exit=$?"
