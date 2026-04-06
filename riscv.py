# To execute the program:
#  ~/tmp/gem5/build/ALL/gem5.opt --debug-flags=Exec,DRAM,Commit,Cache --debug-file=trace.txt riscv.py
# ~/tmp/gem5/build/ALL/gem5.opt --debug-flags=Exec,Cache,TLB,MemoryAccess  --debug-file=trace.txt riscv.py
# ../gem5/util/decode_packet_trace.py m5out/mem_trace.out.gz --output decoded_trace.txt


import m5
from m5.objects import *


m5.util.addToPath("~/tmp/gem5")


class L1Cache(Cache):
    """Simple L1 Cache with default values"""

    assoc = 2 # Associativity
    tag_latency = 2 # Time to access the tag
    data_latency = 2 # Time to access the data
    response_latency = 2 # Time to respond to a request
    mshrs = 4 # Number of requests that can be handled simultaneously
    tgts_per_mshr = 20 # Coalesced requests targeting the same block

    def __init__(self, options=None):
        super().__init__()
        pass

    def connectBus(self, bus):
        """Connect this cache to a memory-side bus"""
        self.mem_side = bus.cpu_side_ports

    def connectCPU(self, cpu):
        """Connect this cache's port to a CPU-side port
        This must be defined in a subclass"""
        raise NotImplementedError


class L1ICache(L1Cache):
    """Simple L1 instruction cache with default values"""

    # Set the default size
    size = "16KiB"

    def __init__(self, opts=None):
        super().__init__(opts)
        if not opts or not opts.l1i_size:
            return
        self.size = opts.l1i_size

    def connectCPU(self, cpu):
        """Connect this cache's port to a CPU icache port"""
        self.cpu_side = cpu.icache_port


class L1DCache(L1Cache):
    """Simple L1 data cache with default values"""

    # Set the default size
    size = "64KiB"

    def __init__(self, opts=None):
        super().__init__(opts)
        if not opts or not opts.l1d_size:
            return
        self.size = opts.l1d_size

    def connectCPU(self, cpu):
        """Connect this cache's port to a CPU dcache port"""
        self.cpu_side = cpu.dcache_port


class L2Cache(Cache):
    """Simple L2 Cache with default values"""

    # Default parameters
    size = "256KiB"
    assoc = 8
    tag_latency = 20
    data_latency = 20
    response_latency = 20
    mshrs = 20
    tgts_per_mshr = 12


    def __init__(self, opts=None):
        super().__init__()
        if not opts or not opts.l2_size:
            return
        self.size = opts.l2_size

    def connectCPUSideBus(self, bus):
        self.cpu_side = bus.mem_side_ports

    def connectMemSideBus(self, bus):
        self.mem_side = bus.cpu_side_ports

system = System()

system.clk_domain = SrcClockDomain()
system.clk_domain.clock = "1GHz"
system.clk_domain.voltage_domain = VoltageDomain()

system.mem_mode = "timing"
system.mem_ranges = [AddrRange("512MiB")]
# In order core: fetch → decode → execute → memory → writeback

# Out of order processor with 3-wide fetch, decode, and issue, and 128 ROB entries
# system.cpu = RiscvO3CPU()
system.cpu = RiscvTimingSimpleCPU()


system.cpu.icache = L1ICache()
system.cpu.dcache = L1DCache()

# Connect the instruction and data caches to the CPU
system.cpu.icache.connectCPU(system.cpu)
system.cpu.dcache.connectCPU(system.cpu)

system.membus = SystemXBar()

# Create a memory bus, a coherent crossbar, in this case
system.l2bus = L2XBar()

# Hook the CPU ports up to the l2bus
system.cpu.icache.connectBus(system.l2bus)
system.cpu.dcache.connectBus(system.l2bus)

# Create an L2 cache and connect it to the l2bus
system.l2cache = L2Cache()
system.l2cache.connectCPUSideBus(system.l2bus)
# Connect the L2 cache to the membus
system.l2cache.connectMemSideBus(system.membus)


system.cpu.createInterruptController()

# See https://github.com/gem5/gem5/blob/stable/src/mem/MemCtrl.py
# See article in https://akolli.github.io/pubs/gem5-ispass14.pdf
system.mem_ctrl = MemCtrl()

# See https://github.com/gem5/gem5/blob/stable/src/mem/DRAMInterface.py
# Based on Micron MT41J512M8-125E, which is a 512Mb (64MB) DDR3 DRAM chip with 8 banks and an 8-bit data bus
# The datasheet is https://www.alldatasheet.com/datasheet-pdf/view/526229/MICRON/MT41J512M4.html
system.mem_ctrl.dram = DDR3_1600_8x8() 

system.mem_ctrl.dram.range = system.mem_ranges[0]
#system.mem_ctrl.port = system.membus.mem_side_ports

system.monitor = CommMonitor()
system.monitor.trace = MemTraceProbe()
system.monitor.trace.trace_file = "mem_trace.out"

# connect bus to monitor
system.monitor.cpu_side_port = system.membus.mem_side_ports

# connect monitor to memory controller
system.monitor.mem_side_port = system.mem_ctrl.port



system.system_port = system.membus.cpu_side_ports


thispath = os.path.dirname(os.path.realpath(__file__))
binary = os.path.join(
    thispath,
    "./",
    "memloop",
)

system.workload = SEWorkload.init_compatible(binary)

process = Process()
process.cmd = [binary]
system.cpu.workload = process
system.cpu.createThreads()

root = Root(full_system=False, system=system)
m5.instantiate()


print(f"Beginning simulation!")
exit_event = m5.simulate()

print(f"Exiting @ tick {m5.curTick()} because {exit_event.getCause()}")



