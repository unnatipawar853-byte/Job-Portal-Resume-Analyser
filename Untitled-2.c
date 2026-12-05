#include <stdio.h>
#include <unistd.h>
int main()
{
int pid=fork();
if(pid==0)
{
sleep(5);
printf("Child Process\n");
printf("Child PID = %d\n",getpid());
printf("Parent PID = %d\n",getppid());
}
else
{
printf("Parent Process\n");
printf("Parent is terminated\n");
}
return 0;
}