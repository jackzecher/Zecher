import workerBuild from 'nw:world-worker';

// One batch of each kind can be in flight. The renderer keeps the current
// terrain visible until a complete replacement has been assembled.
export class WorldStream {
  constructor(options) {
    this.pending = new Map();
    this.results = new Map();
    if (typeof Worker === 'undefined') return;
    try {
      if (workerBuild.source) this.url = URL.createObjectURL(new Blob([workerBuild.source], {type: 'text/javascript'}));
      this.worker = new Worker(this.url || workerBuild.url);
      this.worker.onmessage = ({data: {kind, results}}) => {
        if (kind === 'ready') { this.releaseURL(); return; }
        clearTimeout(this.pending.get(kind));
        this.pending.delete(kind);
        this.results.set(kind, results);
      };
      this.worker.onerror = this.worker.onmessageerror = () => this.dispose();
      this.worker.postMessage({kind: 'init', ...options});
    } catch (error) {
      this.dispose();
    }
  }

  get enabled() { return !!this.worker; }

  request(kind, jobs) {
    if (!this.worker || jobs.length === 0 || this.pending.has(kind) || this.results.has(kind)) return;
    try {
      this.worker.postMessage({kind, jobs});
      this.pending.set(kind, setTimeout(() => this.dispose(), 30000));
    } catch (error) {
      this.dispose();
    }
  }

  take(kind) {
    const results = this.results.get(kind);
    this.results.delete(kind);
    return results || [];
  }

  releaseURL() {
    if (this.url) URL.revokeObjectURL(this.url);
    this.url = null;
  }

  dispose() {
    this.worker?.terminate();
    this.worker = null;
    this.releaseURL();
    for (const timer of this.pending.values()) clearTimeout(timer);
    this.pending.clear();
    this.results.clear();
  }
}
