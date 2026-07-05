import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;

public class DecompFont extends GhidraScript {
    public void run() throws Exception {
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        FunctionManager fm = currentProgram.getFunctionManager();
        long[] targets = {0x089f756cL, 0x089f8590L, 0x08a883c4L, 0x08a88b8cL, 0x08a877f8L};
        for (long ai : targets) {
            Address addr = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(ai);
            Function func = fm.getFunctionContaining(addr);
            println("=========== FUNC @ 0x"+Long.toHexString(ai)+" ===========");
            if (func==null){ println("(no function)"); continue; }
            DecompileResults r = di.decompileFunction(func, 90, monitor);
            if (r!=null && r.decompileCompleted()) println(r.getDecompiledFunction().getC());
            else println("decompile FAILED");
        }
    }
}
