-- Drive a second SNES implementation through the same cartridge by controller.
-- The harness injects the linker symbol table and a resume flag above this code.
local function word(key,slot)
    return emu.read16(address[key]+2*(slot or 0), emu.memType.snesWorkRam, false)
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

local function steer(dx,dy,pad)
    if math.abs(dx)>math.abs(dy) then pad[dx>0 and "right" or "left"]=true
    else pad[dy>0 and "down" or "up"]=true end
end

local function pulse(pad)
    if word("weapon")~=0 then pad.r=frame%8==0
    else pad.y=word("reload")==0 end
end

local function drive(pad)
    local job,goal,phase=word("job"),word("goal"),word("actorPhase")
    local walking=word("walking")~=0
    local tx,ty=offset(goal)
    local r=math.max(math.abs(tx),math.abs(ty))
    local x,y=word("px"),word("py")
    local dx,dy=word("focusX")-x,word("focusY")-y
    local d=math.max(math.abs(dx),math.abs(dy))
    local tap=frame%8==0
    local tape=job==20 and phase==2 and word("stepCount")>0
    if job==24 and d<49 then
        pad.a=word("speed")==0 and tap
        pad.b=not pad.a
        return
    end
    if (job==4 or tape) and d<85 then
        if walking then
            if d<=17 then pad.b=true else steer(dx,dy,pad) end
            return
        end
        if d<46 then pad.x=tap pad.b=not tap return end
    elseif job==12 then
        if r<(walking and 12 or 28) and tap then pad.x=true return end
    elseif walking then
        local nearest,bx,by=100000,nil,nil
        for i=12,13 do
            if word("carMode",i)~=0 then
                local a,b=word("carX",i)-x,word("carY",i)-y
                local distance=math.abs(a)+math.abs(b)
                if distance<nearest then nearest,bx,by=distance,a,b end
            end
        end
        if bx then steer(bx,by,pad) end
        pad.x=tap
        return
    end
    if job==8 or job==10 or job==16 then
        local node=word("nearNode")
        if not through or through==node then through=node==494 and 539 or 494 end
        follow(through,pad)
        if job~=8 then pulse(pad) end
    elseif job==12 then follow(goal,pad)
    elseif job==20 or job==22 then
        if phase==2 then pad.b=true return end
        if d<80 then steer(dx,dy,pad) else follow(goal,pad) end
        if math.abs(dx)+math.abs(dy)<54 then pulse(pad) end
    elseif job==2 and d<49 then pad.b=true pulse(pad)
    elseif (job==6 or job==18 or job==14) and d<50 then pad.b=true
    elseif word("nearNode")==goal and r<64 then steer(dx,dy,pad)
    else follow(goal,pad) end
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
