#!/bin/bash
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=20
#SBATCH --mem-per-cpu=8GB
#SBATCH --time=48:00:00
#SBATCH --account=open
#SBATCH --partition=open
#SBATCH --job-name=001slab02sy
#SBATCH --output=job.out
#SBATCH --error=job.err

#SBATCH --mail-user=rna5137@psu.edu
#SBATCH --mail-type=END,FAIL

ulimit -s unlimited
export OMP_NUM_THREADS=1
echo "SLURM_NTASKS: " $SLURM_NTASKS

cd $SLURM_SUBMIT_DIR

module purge
module use /storage/icds/RISE/sw8/modules
module load vasp/vasp-6.4.1v
srun -n $SLURM_NTASKS vasp_std
