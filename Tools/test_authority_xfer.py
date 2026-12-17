"""Compile the real Generals SX Blackboard and CP xfer blocks against a bounded
memory stream. No game process, save files, engine edits, or deployed binaries.
Tests the on-disk field order of the AI tail (after v4), not the rest of a .sav.
Run from GAME with python -B Contra_S/Tools/test_authority_xfer.py.
"""
from pathlib import Path
import os
import re
import subprocess
import tempfile

MOD = Path(__file__).resolve().parents[1]
SRC = MOD.parent.parent / "Contra_SX_Source"
REPO = SRC / "GeneralsGameCode"
ENGINE = REPO / "GeneralsMD/Code/GameEngine"
VCVARS = Path(r"C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars32.bat")
OLD = {5: "6B23DB7C", 6: "6B23DF3D", 7: "6B23E8D7", 8: "6B23EA4A"}
SIZES = {5: 405, 6: 865, 7: 4769, 8: 4909, 9: 5217}


def read(path):
    return path.read_text(encoding="utf-8", errors="replace")


def added(patch, name):
    block, = [b for b in patch.split("diff --git a/") if "/" + name + " b/" in b]
    return "\n".join(line[1:] for line in block.splitlines() if line.startswith("+"))


def function(text, marker):
    start = text.index(marker)
    return text[start:text.index("\n}", start) + 2]


# The transfer functions for scalars and Coord3D below come directly from Xfer.cpp.
# The stream uses the Win32 widths from BaseTypes.h, GameType.h and Xfer.h.
PREAMBLE = r"""
#include <algorithm>
#include <cassert>
#include <cstdio>
#include <cstring>
#include <vector>
using Int = int;
using UnsignedInt = unsigned;
using UnsignedShort = unsigned short;
using Real = float;
using Bool = bool;
using XferVersion = unsigned char;
using Color = int;
enum ObjectID : Int { INVALID_ID = 0 };
struct Coord3D { Real x,y,z; void zero(){x=y=z=0;} };
static_assert(sizeof(Bool)==1 && sizeof(Int)==4 && sizeof(ObjectID)==4 && sizeof(Coord3D)==12);
constexpr Bool TRUE = true, FALSE = false;
constexpr Int LOGICFRAMES_PER_SECOND = 30;
enum Mode { XFER_SAVE, XFER_LOAD, XFER_INVALID_VERSION };
#define DEBUG_CRASH(x) ((void)0)
using Bytes = std::vector<unsigned char>;
struct Xfer {
    Mode mode;
    Bytes bytes;
    size_t readPos = 0;
    Mode getXferMode() const { return mode; }
    void xferImplementation(void *ptr, Int n) {
        auto p = static_cast<unsigned char*>(ptr);
        if(mode == XFER_SAVE) bytes.insert(bytes.end(), p, p+n);
        else {
            assert(readPos+n <= bytes.size());
            memcpy(p,bytes.data()+readPos,n);
            readPos+=n;
        }
    }
    void xferVersion(XferVersion*, XferVersion);
    void xferBool(Bool*);
    void xferInt(Int*);
    void xferUnsignedInt(UnsignedInt*);
    void xferUnsignedShort(UnsignedShort*);
    void xferObjectID(ObjectID*);
    void xferReal(Real*);
    void xferCoord3D(Coord3D*);
};
template<class T> Bytes save(T &state) {
    Xfer writer{XFER_SAVE};
    state.xfer(&writer);
    return writer.bytes;
}
template<class T> void load(T &state, const Bytes &bytes) {
    Xfer reader{XFER_LOAD,bytes};
    state.xfer(&reader);
    assert(reader.readPos == bytes.size());
}
"""


def primitives():
    x = read(REPO / "Core/GameEngine/Source/Common/System/Xfer.cpp")
    return "\n".join(function(x, "void Xfer::xfer" + name + "(") for name in (
        "Version", "Bool", "Int", "UnsignedInt", "UnsignedShort", "ObjectID", "Real", "Coord3D"))


def ai(name, header, body, current=False):
    fields = header[header.index("enum CsxUtilityAction"):
                    header.index("\n\t};", header.index("struct CsxBlackboard")) + 4]
    v = int(re.search(r"XferVersion currentVersion = (\d+);", body)[1])
    # Each archived patch supplied the same version prefix and base-class call.
    # Keep only the AI version byte + the Blackboard extension for this fixture.
    tail = function(body, "if (version >= 5) {")
    code = f"struct {name} {{\n" + fields + "\nCsxBlackboard m_csxBlackboard{};\n"
    if current:
        init = body[body.index("m_csxBlackboard.reservedEconomyCash = 0;"):
                    body.index("if (p->getPlayerIndex() >= 0 && p->getPlayerIndex() < CSX_ARMY_DEBUG_PLAYERS)")]
        code += name + "() {\n" + init + "\n}\n"
    code += f"""
    void xfer(Xfer *xfer) {{
        XferVersion version = {v};
        xfer->xferVersion(&version,{v});
        {tail}
}};
"""
    return code, v


AI_TEST = r"""
template<int version, class T> void seed(T& ai) {
    auto &b=ai.m_csxBlackboard;
    b.reservedEconomyCash=2468; b.ironCoreActive=true;
    b.nextGeneralFrame=5321; b.nextSquadLeaderFrame=5378;
    b.topAction=4; b.topScore=712; b.totalFailedAttempts=17;
    for(int i=0;i<10;++i) b.actionCooldownUntil[i]=7600+i*10;
    for(int i=0;i<4;++i)
        b.builderTokens[i]={true,ObjectID(101+i),ObjectID(201+i),i+1,
            {10.f+i,12.5f,17.f},2200u+i,2400u+i,2350u+i,113.75f,3+i};
    for(int i=0;i<8;++i) b.failedSpots[i]={{15.f+i,33.f,10.f},7000u+i,i+1};
    if constexpr(version>=6) {
        b.difficultyTier=3; b.profileIndex=13;
        for(int i=0;i<12;++i) b.weightJitter[i]=i-5;
        b.reactionReadyFrame=9234; b.nextFogScanFrame=9280; b.nextReconScanFrame=12000;
        b.nextAreaStrikeFrame=12789; b.nextDemoTacticsFrame=12800;
        for(int i=0;i<16;++i) b.fogMemory[i]={{110.f+i,220.f,300.f},9080u+i,42+i,i%4+1};
    }
    if constexpr(version>=7) {
        b.nextInfluenceFrame=19020; b.nextCaptainFrame=19055; b.objectiveCount=12;
        for(int i=0;i<12;++i) b.objectives[i]={i<6 ? 101+i : 300+i, i<6?1:3,
            {54.f+i,90.f,2.f},210.f,440+i,23+i,18900u+i,-1,4,20200u+i,i%2};
        for(int i=0;i<4;++i) {
            auto &c=b.captains[i]; c.active=true; c.objectiveId=101+i;
            c.assignedFrame=18000u+i; c.nextOrderFrame=18955u+i; c.stallChecks=i%2;
        }
        for(int i=0;i<400;++i){b.infEnemyThreat[i]=55+i;b.infEnemySeenFrame[i]=15100u+i;}
    }
    if constexpr(version>=8) {
        b.depotState=3; b.lockedPileId=ObjectID(210); b.ownerTaskId=660;
        b.relocateCooldownUntilFrame=24000; b.dangerAbortCooldownUntilFrame=19600;
        b.depotUnitId=ObjectID(1317); b.depotTargetPos={523.5f,754.f,4.f};
        b.depotTimeoutFrame=19999; b.depotLastDistSqr=363443;
        for(int i=0;i<8;++i) b.dangerPiles[i]={ObjectID(210+i),19500u+i,18901u+i};
    }
    if constexpr(version>=9) {
        b.scriptHintCooldownFrame=24990;
        for(int i=0;i<4;++i) {
            auto &c=b.captains[i]; c.assignedCount=16-i; c.desiredForceSize=16;
            c.lastAttackFrame=18923u+i;
            for(int j=0;j<c.assignedCount;++j) c.assignedUnits[j]=ObjectID(600+i*16+j);
        }
    }
}
template<int version, class Original, class Current> void test_ai(size_t size) {
    Original src;
    seed<version>(src);
    Bytes bytes=save(src);
    if(bytes.size()!=1+size) fprintf(stderr,"AI v%d expected %zu bytes, got %zu\n", version,size,bytes.size()-1);
    assert(bytes.size()==1+size && bytes[0]==version);
    if constexpr(version==9) {
        // Freeze the v9 wire layout independently of the reader and writer.
        auto tail=bytes.data()+bytes.size()-308;
        auto word=[tail](int offset){ UnsignedInt x; memcpy(&x,tail+offset,4);return x; };
        for (int c=0;c<4;++c) {
            const int offset=76*c;
            for(int i=0;i<16;++i)
                assert(word(offset+4*i)==(i<16-c ? 600+c*16+i : 0));
            assert(word(offset+64)==16-c && word(offset+68)==16 && word(offset+72)==18923u+c);
        }
        assert(word(304)==24990u);
    }
    Current got, expected;
    // Detect a missing old-version reset even if the destination slot was reused.
    if constexpr(Current::hasCombat && version < 9) {
        got.m_csxBlackboard.scriptHintCooldownFrame=999;
        for(auto &c:got.m_csxBlackboard.captains) {
            c.assignedCount=2; c.desiredForceSize=3; c.lastAttackFrame=88;
            for(auto &id:c.assignedUnits) id=ObjectID(99);
        }
    }
    load(got,bytes);
    seed<version>(expected);
    assert(save(got)==save(expected));
    auto &b=got.m_csxBlackboard;
    if constexpr(Current::hasCombat) {
        if constexpr(version<9) {
            assert(b.scriptHintCooldownFrame==0);
            for(auto &c:b.captains) {
                assert(c.assignedCount==0 && c.desiredForceSize==0 && c.lastAttackFrame==0);
                for(auto id:c.assignedUnits) assert(id==INVALID_ID);
            }
        } else {
            assert(b.scriptHintCooldownFrame==24990);
            for(int i=0;i<4;++i) {
                auto &c=b.captains[i];
                assert(c.assignedCount==16-i && c.desiredForceSize==16 && c.lastAttackFrame==18923u+i);
                for(int j=0;j<c.assignedCount;++j) assert(c.assignedUnits[j]==ObjectID(600+i*16+j));
            }
        }
    }
    printf("PASS AI v%d -> v%d: %zu Blackboard bytes, exact read and re-encode\n",version,Current::schema,size);
}
"""


def cp():
    header = read(ENGINE / "Include/GameLogic/VictoryConditions.h")
    cpp = read(ENGINE / "Source/GameLogic/ScriptEngine/VictoryConditions.cpp")
    definitions = header[header.index("enum CsxControlPointState"):
                         header.index("CsxControlPointManager &GetControlPointManager()")]
    # No game or renderer is running. Use the real manager reset with no partition
    # and verify that loading requests one render snapshot refresh.
    return definitions.replace("private:", "public:") + r"""
struct Partition { void undoShroudReveal(Real,Real,Real,UnsignedShort){} };
Partition *ThePartitionManager=nullptr;
int refreshed=0;
CsxControlPointManager::CsxControlPointManager() { memset(this,0,sizeof(*this));reset(); }
void CsxControlPointManager::refreshRenderSnap() {++refreshed;}
""" + function(cpp, "void CsxControlPointManager::reset()") + "\n" + function(
        cpp, "void CsxControlPointManager::xfer(Xfer *xfer)") + r"""
void test_cp(int count,int phase,bool warning,bool overtime) {
    CsxControlPointManager src, dst;
    src.m_zoneCount=src.m_initialZoneCount=count;src.m_enabled=count!=0;
    src.m_currentPhase=phase;src.m_isOvertime=overtime;
    src.m_zoneWarningEndFrame=warning?19680:0;
    src.m_nextUpdateFrame=overtime?50430:phase?19020:11700;
    for(int i=0;i<16;++i) src.m_playerScoreInternal[i]=phase*6000000+17*i;
    for(int i=0;i<count;++i) {
        auto &z=src.m_zones[i];
        z.pos={113.f+i,243.f+i,5.f}; z.radius=210.f;
        z.isFinalCandidate=i<2; z.ownerPlayerIndex=i+2; z.capturingPlayerIndex=i+3;
        z.state=(phase && i>=(phase==3?1:3))?(warning?CP_STATE_WARNING_CLOSE:CP_STATE_CLOSED):CP_STATE_ACTIVE;
        z.progress=i*10; z.validUnitCount=i+1; z.shroudMask=1u<<(i+2);
    }
    Bytes data=save(src);
    assert(data.size()==111+43*count && data[0]==1);
    int old=refreshed;
    load(dst,data);
    assert(refreshed==old+1 && save(dst)==data);
    assert(dst.m_zoneWarningEndFrame==src.m_zoneWarningEndFrame && dst.m_currentPhase==phase);
    printf("PASS CP v1: zones=%d phase=%d warning=%d overtime=%d bytes=%zu\n",
           count,phase,warning,overtime,data.size());
}
"""


def program():
    code = [PREAMBLE, primitives(), cp()]
    for v, stamp in OLD.items():
        path, = (SRC / "builds").glob("*_" + stamp + "/ContraSX_source.patch")
        patch = read(path)
        block, version = ai(f"Old{v}", added(patch, "AISkirmishPlayer.h"),
                            added(patch, "AISkirmishPlayer.cpp"))
        if version != v:
            raise ValueError(f"Expected v{v} in {path}, got {version}")
        code.append(block)
    block, current = ai("Current", read(ENGINE / "Include/GameLogic/AISkirmishPlayer.h"),
                        read(ENGINE / "Source/GameLogic/AI/AISkirmishPlayer.cpp"), True)
    if current not in (8, 9):
        raise ValueError(f"Unsupported current version {current}")
    code.append(block.replace("struct Current {", "struct Current {"
                             f" static constexpr int schema={current};"
                             " static constexpr bool hasCombat=schema>=9;"))
    code += [AI_TEST, "int main() { setvbuf(stdout,nullptr,_IONBF,0);"]
    for v in OLD:
        code.append(f"test_ai<{v},Old{v},Current>({SIZES[v]});")
    code.append(f"test_ai<{current},Current,Current>({SIZES[current]});")
    code.append("""
    test_cp(0,0,false,false); test_cp(4,0,false,false);
    test_cp(6,0,false,false); test_cp(6,1,true,false);
    test_cp(6,1,false,false); test_cp(6,3,false,true);
    return 0;
}
""")
    return "\n".join(code)


def main():
    source = program()
    with tempfile.TemporaryDirectory(prefix="xfer_test_", dir=MOD) as d:
        folder = Path(d).resolve()
        if folder.parent != MOD or not folder.name.startswith("xfer_test_"):
            raise ValueError("Unexpected test path")
        (folder / "fixture.cpp").write_text(source, encoding="utf-8")
        env = dict(os.environ, TEMP=d, TMP=d)
        command = (f'call "{VCVARS}" >nul && cl /nologo /std:c++17 /utf-8 '
                   '/EHsc /UNDEBUG /W3 fixture.cpp /Fe:fixture.exe')
        subprocess.run(command, shell=True, cwd=folder, env=env, check=True, timeout=120)
        subprocess.run([str(folder / "fixture.exe")], cwd=folder, env=env, check=True, timeout=15)


if __name__ == "__main__":
    main()

