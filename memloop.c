/*
 
To compile the  program using the riscv compiler:  
riscv64-linux-gnu-gcc -O2 -static a.c -o hello_riscv

To compile with the gem5 commands, you have to build libm5.a:

First, create the riscv-alias:
mkdir -p ~/bin/riscv-alias
ln -s $(which riscv64-linux-gnu-gcc) ~/riscv-alias/riscv64-unknown-linux-gnu-gcc
ln -s $(which riscv64-linux-gnu-g++) ~/riscv-alias/riscv64-unknown-linux-gnu-g++
ln -s $(which riscv64-linux-gnu-ar)  ~/riscv-alias/riscv64-unknown-linux-gnu-ar
ln -s $(which riscv64-linux-gnu-as)  ~/riscv-alias/riscv64-unknown-linux-gnu-as
ln -s $(which riscv64-linux-gnu-ld)  ~/riscv-alias/riscv64-unknown-linux-gnu-ld
export PATH=~/bin/riscv-alias:$PATH

go to : 
cd /home/eric/tmp/gem5/util/m5
build the library
scons build/riscv/out/m5
the result is in /home/eric/tmp/gem5/util/m5/build/riscv/out
and compile the program:

riscv64-linux-gnu-gcc -O2 -static -I /home/eric/tmp/gem5/include/gem5/ -I /home/eric/tmp/gem5/include/  memloop.c /home/eric/tmp/gem5/util/m5/build/riscv/out/libm5.a -march=rv64gc -mabi=lp64d -o memloop

To get the assembly code:
 riscv64-linux-gnu-objdump -d memloop > memloop.asm
*/

#include <stdio.h>
#include <stdint.h>
#include "m5ops.h"

    uint64_t data[1000];   // large enough for 100 accesses
    uint64_t *base = data;
    

void test(){


    m5_reset_stats(0, 0);
    // Start gem5 trace
   //m5_work_begin(0, 0);


    // Inline RISC-V assembly: 100 reads from base
    __asm__ volatile (
        "nop\n" 
        "mv t0, %0\n"          // t0 = base pointer
        "li t1, 200\n"         // loop counter = 100
        "1:\n"
        "ld t2, 0(t0)\n"       // load from memory
        "addi t0, t0, 8\n"     // move to next 8-byte word
        "addi t1, t1, -1\n"
        "bnez t1, 1b\n"        // loop if t1 != 0
        :
        : "r"(base)
        : "t0", "t1", "t2", "memory"
    );

    // End gem5 trace
    //m5_work_end(0, 0);
    m5_dump_stats(0, 0);
}

int main() {


    printf("Starting application.\n");
    printf("Address of data: %p\n", (void*)base);

    test();

    printf("Done memory accesses.\n");
    return 0;
}