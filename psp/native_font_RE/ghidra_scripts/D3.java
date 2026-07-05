import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;

public class D3 extends GhidraScript {
    public void run() throws Exception {
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        FunctionManager fm = currentProgram.getFunctionManager();
        long[] targets = {0x089f8368L, 0x08b11e68L, 0x089f88f8L, 0x08a89d14L};
        for (long ai : targets) {
            Address addr = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(ai);
            Function func = fm.getFunctionContaining(addr);
            println("=========== FUNC @ 0x"+Long.toHexString(ai)+" ===========");
            if (func==null){ println("(no function)"); continue; }
            DecompileResults r = di.decompileFunction(func, 120, monitor);
            if (r!=null && r.decompileCompleted()) println(r.getDecompiledFunction().getC());
            else println("decompile FAILED");
        }
    }
}
