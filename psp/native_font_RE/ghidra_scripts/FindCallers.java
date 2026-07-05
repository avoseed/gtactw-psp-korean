import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.*;
import ghidra.program.model.listing.*;
import ghidra.program.model.address.*;
import ghidra.program.model.symbol.*;
import java.util.*;

public class FindCallers extends GhidraScript {
    public void run() throws Exception {
        DecompInterface di = new DecompInterface();
        di.openProgram(currentProgram);
        FunctionManager fm = currentProgram.getFunctionManager();
        ReferenceManager rm = currentProgram.getReferenceManager();
        long[] targets = {0x089f756cL};
        LinkedHashSet<Long> callers = new LinkedHashSet<>();
        for (long ai : targets) {
            Address addr = currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(ai);
            ReferenceIterator it = rm.getReferencesTo(addr);
            while (it.hasNext()) {
                Reference r = it.next();
                Function f = fm.getFunctionContaining(r.getFromAddress());
                if (f!=null) callers.add(f.getEntryPoint().getOffset());
            }
        }
        println("callers of 0x89f756c: "+callers.size());
        for (Long c : callers) {
            Function func = fm.getFunctionAt(currentProgram.getAddressFactory().getDefaultAddressSpace().getAddress(c));
            println("=========== CALLER @ 0x"+Long.toHexString(c)+" ===========");
            DecompileResults r = di.decompileFunction(func, 120, monitor);
            if (r!=null && r.decompileCompleted()) println(r.getDecompiledFunction().getC());
            else println("decompile FAILED");
        }
    }
}
