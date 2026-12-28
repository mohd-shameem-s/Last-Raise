/* Dependency-free regression tests for the v1.2.0 layout refinement. */
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");

const root = path.join(__dirname, "..", "static");
const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "last-raise.css"), "utf8");
const init = fs.readFileSync(path.join(root, "last-raise-init.js"), "utf8");
const app = fs.readFileSync(path.join(root, "app.js"), "utf8");

const buttons = [...html.matchAll(/<button[^>]*class="[^"]*room-icon-action[^"]*"[^>]*id="([^"]+)"[^>]*aria-label="[^"]+"[^>]*>[\s\S]*?<\/button>/g)];
assert.deepEqual(buttons.map(m => m[1]), ["copyCode", "shareInvite", "lobbyWishlistBtn", "lobbyPlayersBtn", "leaveRoomBtn"]);
for (const [button] of buttons) {
    assert.match(button, /<svg class="room-action-icon"/);
    assert.match(button, /<span class="room-action-label"/);
}
assert.doesNotMatch(html, /class="lobby-quick-links"/);
assert.match(css, /#game\.lobby-active \.game-top \.invite-actions\s*\{[^}]*grid-template-columns:\s*repeat\(5,/);
assert.match(css, /#game\.lobby-active \.game-top \.room-action-label\s*\{\s*display:\s*none/);
assert.match(html, /class="room-settings-grid"[\s\S]*?id="coins"[\s\S]*?id="increment"[\s\S]*?id="currency"[\s\S]*?id="duration"/);
console.log("PASS: five accessible lobby icons, mobile layout rules, desktop labels, combined room settings.");

const intro = init.slice(init.indexOf("    // Replay after"), init.lastIndexOf("})();"));
const storage = new Map();
const idleLimit = 15 * 60 * 1000;
let now = 1000;

function launch(roomCode = null, reducedMotion = false) {
    const events = {};
    const classes = new Set(["hidden"]);
    const timers = new Map();
    let next = 1, plays = 0;

    const document = {documentElement:{dataset:{}}, hidden:false, addEventListener: (name, fn) => events[name] = fn};
    const window = {addEventListener: (name, fn) => events[name] = fn};
    const splash = {
        classList: {
            add: x => classes.add(x),
            remove: x => { classes.delete(x); if (x === "hidden") plays++; }
        },
        addEventListener() {}
    };
    vm.runInNewContext(intro, {
        $: () => splash,
        Date: {now: () => now},
        document, window, roomCode, sound:false,
        matchMedia: () => ({matches:reducedMotion}),
        localStorage: {
            getItem: key => storage.get(key),
            setItem: (key, val) => storage.set(key, val)
        },
        setInterval: () => 1,
        setTimeout: (fn, delay) => { assert.equal(delay,4000); const id = next++; timers.set(id, fn); return id; },
        clearTimeout: id => timers.delete(id)
    });
    return {
        get plays() { return plays; },
        hide() { document.hidden = true; events.visibilitychange(); },
        resume() { document.hidden = false; events.visibilitychange(); },
        close() { events.pagehide(); },
        finish() { [...timers.values()].forEach(fn => fn()); }
    };
}

let a = launch();
assert.equal(a.plays, 1);
a.finish(); a.close();
now += idleLimit - 1;
let b = launch();
assert.equal(b.plays, 0);
b.hide(); now += idleLimit; b.resume();
assert.equal(b.plays, 1);
b.finish(); b.close();
now += idleLimit;
let c = launch();
assert.equal(c.plays, 1);
c.finish(); c.close();
now += idleLimit;
assert.equal(launch("ABC123").plays, 0);
now += idleLimit;
assert.equal(launch(null, true).plays, 0);
console.log("PASS: first launch, quick reopen, 15-minute reopen and background resume, room and reduced-motion protection.");

const start = app.indexOf("function acceptRoomState(");
const accept = app.slice(start, app.indexOf("setInterval(() => {", start));
let synced = 0;
const context = {
    roomCode:"ABC123",
    state:{room:{code:"ABC123",revision:3,status:"live"},auction_remaining:40,start_remaining_ms:0},
    applyPresence(){}, startingAuction:()=>false, updateStartCountdown(){},
    render(){}, setCloudClock(){}, paintCloudTimer(){},
    syncReactions(){ synced++; }
};
vm.createContext(context);
vm.runInContext(accept, context);
context.acceptRoomState({
    room:{code:"ABC123",revision:3,status:"live"},
    players:[],auction_remaining:40,reactions:[{id:"abc",emoji:"🔥"}]
});
assert.equal(synced,1);
assert.equal(context.state.reactions[0].emoji,"🔥");
console.log("PASS: same-revision snapshot forwards received reactions.");
assert.match(css, /#game\.results-active \.game-top \.invite-actions\s*\{[^}]*grid-template-columns:\s*repeat\(3,/);
assert.match(html, /dataset\.introPending = "true"/);
assert.match(html, /html\[data-intro-pending\] body > :not\(#introSplash\)/);
assert.match(css, /intro-playing \.intro-brand[^}]*4s/);
assert.match(html, /id="appDialog"/);
assert.doesNotMatch(app, /\b(?:confirm|alert|prompt)\s*\(/);
console.log("PASS: prepaint splash, four-second animation, three results actions, themed dialog.");

// Simulate the readiness transition and mobile/desktop action relocation.
const lobbySection = app.slice(app.indexOf("// All members, including the host"), app.indexOf("function lobbyPlayerCard"));
const elements = new Map();
function element(id) {
    if (!elements.has(id)) elements.set(id, {
        parentElement:null, textContent:"",
        classList:{values:new Set(),toggle(k,v){v?this.values.add(k):this.values.delete(k);}},
        append(child){child.parentElement=this},
        before(child){child.parentElement=this.parentElement}
    });
    return elements.get(id);
}
element("wishlistHeading").parentElement = element("lobbyPanel");
element("hostHint").parentElement = element("roomActions");
const mobileMedia = {matches:true,addEventListener(){}};
let notices = 0, readyCalls = 0, confirmNext;
const lobbyContext = vm.createContext({
    $:element, roomCode:"ABC123",playerId:"host", connected:true, leavingRoom:false,
    state:{room:{status:"lobby",host_id:"host",generation:1},players:[
        {id:"host",ready:0,presence:"online"},{id:"guest",ready:1,presence:"online"}]},
    matchMedia:()=>mobileMedia, document:{hidden:false,querySelector:()=>null,addEventListener(){}},
    confirmApp:()=>{notices++;return new Promise(resolve=>{confirmNext=resolve;});},
    setLobbyReady:value=>{assert.equal(value,true);readyCalls++;}
});
vm.runInContext(lobbySection,lobbyContext);
(async () => {
    vm.runInContext("layoutLobbyActions(); checkHostReadyNotice(); checkHostReadyNotice()",lobbyContext);
    assert.equal(notices,1);
    assert.equal(element("myReadyPanel").parentElement,element("mobileLobbyActions"));
    assert.equal(element("startBtn").parentElement,element("mobileLobbyActions"));
    assert.equal(element("mobileLobbyStatus").textContent,"1/2 players ready");
    confirmNext(true); await Promise.resolve(); await Promise.resolve();
    assert.equal(readyCalls,1);
    lobbyContext.connected=false;
    vm.runInContext("checkHostReadyNotice()",lobbyContext);
    lobbyContext.connected=true;
    vm.runInContext("checkHostReadyNotice()",lobbyContext);
    assert.equal(notices,1);
    lobbyContext.state.players[1].ready=0;
    vm.runInContext("checkHostReadyNotice()",lobbyContext);
    lobbyContext.state.players[1].ready=1;
    vm.runInContext("checkHostReadyNotice()",lobbyContext);
    assert.equal(notices,2);
    lobbyContext.state.room.status="live";
    confirmNext(true); await Promise.resolve(); await Promise.resolve();
    assert.equal(readyCalls,1,"stale confirmation must not act on a new auction");
    mobileMedia.matches=false;
    vm.runInContext("layoutLobbyActions()",lobbyContext);
    assert.equal(element("myReadyPanel").parentElement,element("lobbyPanel"));
    assert.equal(element("startBtn").parentElement,element("roomActions"));
    const reactions = fs.readFileSync(path.join(root,"last-raise.js"),"utf8");
    assert.match(reactions,/querySelector\("\.wallet-strip"\)/);
    assert.match(css,/#auctionPanel #reactionBar:not\(\.hidden\)/);
    assert.equal((html.match(/id="reactionBar"/g)||[]).length,1);
    assert.match(css,/#mobileLobbyActions:not\(\.hidden\)[^{]*\{[^}]*position:\s*sticky/);
    console.log("PASS: host readiness alert deduplication, stale dialog protection, mobile action relocation, single reaction toolbar.");
})().catch(error=>{console.error(error);process.exitCode=1;});
