#!/bin/bash --login
#SBATCH --exclusive              # exclusive node access
#SBATCH -p compute                  # selected queue
#SBATCH --output=%J.o
#SBATCH --error=%J.e
#SBATCH --ntasks-per-node=40     # tasks to run per node
#SBATCH --ntasks=80              # number of parallel processes (tasks)
#SBATCH --time=72:00:00          # time limit
#SBATCH -J NO2-c7
#SBATCH --mail-type=ALL
#SBATCH --account=scw1086

## Usage
#      sbatch script        # submit job
#      squeue               # job status

# load the vasp module, it loads required compiler, mpi and mkl libraries
   module purge
   module load vasp/5.4.4
   export OMP_NUM_THREADS=1
   export I_MPI_ADJUST_ALLTOALLV=2
# submit job from example VASP directory - change for your system
   MYPATH=$SLURM_SUBMIT_DIR
   NNODES=$SLURM_NNODES
   NCPUS=$SLURM_NTASKS
   PPN=$SLURM_NTASKS_PER_NODE
# directory to run the job using /scratch/$USER
   WDPATH=/scratch/$USER/$SLURM_JOBID
   rm -rf ${WDPATH} ; mkdir -p ${WDPATH}

   echo Running on host `hostname`
   echo Time is `date`
   echo Directory is `pwd`
   echo SLURM job ID is $SLURM_JOBID
   echo This jobs runs on the following machine: `echo $SLURM_JOB_NODELIST | uniq`
   echo Number of Processing Elements is $NCPUS
   echo Number of mpiprocs per node is $PPN
# ... and change into this directory
   cd ${WDPATH}; env
# copy input data sets to work area
   cp $MYPATH/* .
# Run the parallel program and once finished copy required files and delete the unnecesary ones
   echo VASP Start Time is `date` running NCPUs=$NCPUS PPN=$PPN
   start="$(date +%s)"
   time mpirun vasp_std > vasp_output
# Copy output data to home
   rm ${WDPATH}/CHG ${WDPATH}/EIGENVAL ${WDPATH}/PCDAT ${WDPATH}/XDATCAR ${WDPATH}/IBZKPT ${WDPATH}/WAVECAR 
   mv ${WDPATH}/* ${MYPATH}/
   rm -rf ${WDPATH}
# Record Total time for the job
   stop="$(date +%s)"
   finish=$(( $stop-$start ))
   echo VASP $SLURM_JOBID  Job-Time  $finish seconds

