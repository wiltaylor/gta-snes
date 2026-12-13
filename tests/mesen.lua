-- Drive a second SNES implementation through the same cartridge by controller.
-- The harness injects the linker symbol table and a resume flag above this code.
local function word(key)
    return emu.read16(address[key], emu.memType.snesWorkRam, false)
end

local frame, stage, changed, through, peak = 0, -1, 0, nil, 0
local directions = {"up","right","down","left"}
local function offset(id)
    return (id % 32)*256 - word("px"), math.floor(id/32)*256 - word("py")
end
local function follow(target, pad)
    local node = word("nearNode")
    local dx,dy = offset(node)
    local nextRoad = emu.read(0x100000 + node*1024 + target, emu.memType.snesPrgRom, false)
    local dir
    if nextRoad < 4 then
        if nextRoad % 2 == 0 and math.abs(dx) < 15 and
            ((nextRoad == 0 and dy > -16) or (nextRoad == 2 and dy < 16)) then dir=nextRoad end
        if nextRoad % 2 == 1 and math.abs(dy) < 15 and
            ((nextRoad == 1 and dx < 16) or (nextRoad == 3 and dx > -16)) then dir=nextRoad end
    end
    if not dir then
        if math.max(math.abs(dx),math.abs(dy)) < 10 then pad.b=true return end
        if math.abs(dx)>math.abs(dy) then dir=dx>0 and 1 or 3
        else dir=dy>0 and 2 or 0 end
    end
    pad[directions[dir+1]]=true
    pad.a = (word("nitro")>40 or word("boosting")>0) and target~=node
end

local function drive(pad)
    local job,goal = word("job"),word("goal")
    local walking=word("walking")~=0
    local dx,dy=offset(goal)
    local r=math.max(math.abs(dx),math.abs(dy))
    local tap=frame%8==0
    if job==8 or job==10 or job==16 then
        if walking and tap then pad.x=true return end
        local node=word("nearNode")
        if not through or through==node then through=node==494 and 539 or 494 end
        follow(through,pad)
        pad.y=job~=8 and word("reload")==0
    elseif job==6 then pad.x=walking and tap
    elseif job==12 and r<(walking and 10 or 29) and tap then pad.x=true
    elseif job==14 and r<27 then pad.b=true
    else
        follow(goal,pad)
        if job==2 and r<32 and word("reload")==0 then pad.y=true end
        if job==4 and not walking and r<26 and tap then pad.x=true end
    end
end

local function input()
    frame=frame+1
    if frame<50 then return end
    local pad = {}
    local screen=word("state")
    if frame>30000 or frame-changed>5000 then emu.stop(100+stage) return end
    if resume and frame>160 then emu.stop(20) return end
    if screen==0 or screen==2 or screen==5 then
        pad.start=frame%16==0
    elseif screen==1 then
        if resume then
            if word("stage")==50 and word("freeRide")==1 then emu.stop(73)
            else emu.stop(21) end
            return
        end
        if word("stage")~=stage then
            stage,changed,through=word("stage"),frame,nil
        end
        peak=math.max(peak,word("wanted"))
        drive(pad)
    elseif screen==6 then
        if word("stage")==50 and peak==5 then emu.stop(73)
        else emu.stop(22) end
        return
    end
    emu.setInput(pad,0)
end
emu.addEventCallback(input,emu.eventType.inputPolled)
