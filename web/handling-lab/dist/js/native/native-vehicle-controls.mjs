// Ordinary DB43C0 threshold from resolved gearbox state.
export function idleThreshold(s){return 2.5*Math.abs(s[4]*s[0x14]*s[0x44]*s[0x48]*.10471974313259125);}
