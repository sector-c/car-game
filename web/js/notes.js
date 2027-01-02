// The co-driver's calls as a row of icons, ported from godot/addons/level_kit/PaceNoteStrip.cs.
const MOST = 4, WORD_SECONDS = 2.5, picture = name => `icons/${name}.svg`;

export class NoteStrip {
  constructor(box) {
    this.row = box.appendChild(Object.assign(document.createElement('div'), { className: 'notes' }));
    this.text = box.appendChild(document.createElement('p'));
    this.clear();
  }

  /** Fetches the icons these notes use, so that none arrives late. */
  load(notes) {
    return Promise.all(['and', ...new Set(notes.flatMap(n => n.icons))].map(name => Object.assign(new Image(), { src: picture(name) }).decode()));
  }

  clear() {
    this.shown = [];
    this.age = 9;
    this.text.textContent = '';
    this.draw();
  }

  add(note) {
    // Two calls that come at once are read as one.
    this.text.textContent = note.into && this.age < .3 ? `${this.text.textContent} and ${note.call}` : note.call;
    this.age = 0;
    this.shown.push(note);
    this.draw();
  }

  /** Takes away what the car has driven through. */
  update(distance, delta) {
    this.text.style.opacity = (this.age += delta) < WORD_SECONDS ? 1 : 0;
    const left = this.shown.filter(n => n.end >= distance);
    if (left.length === this.shown.length) return;
    this.shown = left;
    this.draw();
  }

  draw() {
    this.row.replaceChildren(...this.shown.slice(0, MOST).map((n, i) => {
      const call = Object.assign(document.createElement('span'), { className: i && n.into ? 'linked' : '' });
      if (i && n.into) call.append(Object.assign(new Image(), { src: picture('and'), alt: 'and', className: 'and' }));
      call.append(...n.icons.map(name => Object.assign(new Image(), { src: picture(name), alt: '' })));
      return call;
    }));
  }
}
