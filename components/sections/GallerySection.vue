<template>
  <section id="gallery" class="section" aria-labelledby="gallery-title">
    <div class="wrap">
      <p class="eyebrow font-mono">Gallery</p>
      <h2 id="gallery-title" class="h2">The road so far.</h2>

      <ul ref="grid" class="masonry" aria-label="Photo gallery">
        <li v-for="(img, i) in images" v-show="!broken.has(img.src)" :key="img.src" class="tile">
          <button type="button" class="shot skeleton" :aria-label="`Enlarge photo: ${img.alt}`" @click="open(i)">
            <!-- width/height reserve the exact box before the file arrives, so nothing shifts. -->
            <img
              :src="img.src"
              :alt="img.alt"
              :width="img.width"
              :height="img.height"
              loading="lazy"
              decoding="async"
              @load="($event.target as HTMLImageElement).classList.add('loaded')"
              @error="broken.add(img.src)"
            />
            <span class="label" aria-hidden="true">{{ img.alt }}</span>
          </button>
        </li>
      </ul>
    </div>

    <dialog ref="dlg" class="lightbox" data-lenis-prevent aria-label="Photo viewer" @click="onBackdrop" @close="current = -1" @keydown="onKey">
      <template v-if="shown">
        <img :key="shown.src" :src="shown.src" :alt="shown.alt" class="lb-img" />
        <p class="lb-cap">{{ shown.alt }} <span class="text-ink-3">&middot; {{ current + 1 }} / {{ images.length }}</span></p>
        <button type="button" class="lb-btn lb-close" aria-label="Close" @click="dlg?.close()"><X class="w-5 h-5" aria-hidden="true" /></button>
        <button type="button" class="lb-btn lb-prev" aria-label="Previous photo" @click="step(-1)"><ChevronLeft class="w-5 h-5" aria-hidden="true" /></button>
        <button type="button" class="lb-btn lb-next" aria-label="Next photo" @click="step(1)"><ChevronRight class="w-5 h-5" aria-hidden="true" /></button>
      </template>
    </dialog>
  </section>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ChevronLeft, ChevronRight, X } from '@lucide/vue'
// Rebuilt by `python services/imageOptimizer.py` whenever you add photos to public/images/journey/.
import images from '../../data/journey.generated.json'

const dlg = ref<HTMLDialogElement | null>(null)
const grid = ref<HTMLElement | null>(null)
// A photo that fails to load (renamed or deleted file) is hidden instead of leaving an empty skeleton.
const broken = reactive(new Set<string>())

// Photos in the server-rendered HTML can finish downloading before Vue hydrates, so their
// @load event already fired and was missed. Reveal those now; the rest reveal via @load.
onMounted(() => {
  grid.value?.querySelectorAll<HTMLImageElement>('img').forEach((img) => {
    if (img.complete && img.naturalWidth > 0) img.classList.add('loaded')
  })
})
const current = ref(-1)
const shown = computed(() => images[current.value])

const open = (i: number) => {
  current.value = i
  dlg.value?.showModal()
}
const step = (d: number) => (current.value = (current.value + d + images.length) % images.length)
const onKey = (e: KeyboardEvent) => {
  if (e.key === 'ArrowRight') step(1)
  else if (e.key === 'ArrowLeft') step(-1)
}
// A click on the dialog box itself (not its children) is a click on the backdrop.
const onBackdrop = (e: MouseEvent) => {
  if (e.target === dlg.value) dlg.value?.close()
}
</script>

<style scoped>
.eyebrow {
  font-size: 0.85rem;
  color: var(--c-ember-ink);
  margin-bottom: 0.75rem;
}
/* CSS columns: true masonry with no JS, and it reflows from 1 to 4 columns on its own. */
.masonry {
  margin-top: clamp(2.5rem, 6vw, 5rem);
  column-count: 1;
  column-gap: 1rem;
}
@media (min-width: 540px) {
  .masonry { column-count: 2; }
}
@media (min-width: 900px) {
  .masonry { column-count: 3; }
}
@media (min-width: 1280px) {
  .masonry { column-count: 4; }
}
.tile {
  break-inside: avoid;
  margin-bottom: 1rem;
}
.shot {
  display: block;
  width: 100%;
  padding: 0;
  border-radius: 1.1rem;
  cursor: zoom-in;
  /* Skeleton shimmer shows until the photo fades in over it. */
}
.shot img {
  display: block;
  width: 100%;
  height: auto;
  opacity: 0;
  transform: scale(1.02);
  transition: opacity 0.6s var(--ease-out), transform 0.8s var(--ease-out);
}
.shot img.loaded {
  opacity: 1;
  transform: none;
}
/* Once the photo is in, drop the skeleton entirely: its shimmer overlay would otherwise keep
   washing over the picture (very visible in the light theme). */
.shot:has(img.loaded) {
  background: none;
  border-color: transparent;
}
.shot:has(img.loaded)::after {
  display: none;
}

/* Caption slides up over a soft gradient on hover or keyboard focus. */
.shot { position: relative; overflow: hidden; }
.label {
  position: absolute;
  inset: auto 0 0;
  padding: 2.5rem 1rem 0.9rem;
  text-align: left;
  font-size: 0.9rem;
  font-weight: 600;
  line-height: 1.3;
  color: #f8f0e9;
  background: linear-gradient(to top, rgba(8, 5, 12, 0.85), transparent);
  opacity: 0;
  transform: translateY(8px);
  transition: opacity 0.35s var(--ease-out), transform 0.35s var(--ease-out);
  pointer-events: none;
}
.shot:hover .label,
.shot:focus-visible .label {
  opacity: 1;
  transform: none;
}
.shot:hover img.loaded {
  transform: scale(1.03);
}

.lightbox {
  width: 100vw;
  max-width: 100vw;
  height: 100dvh;
  max-height: 100dvh;
  margin: 0;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--c-ink);
}
.lightbox::backdrop {
  background: rgba(8, 5, 12, 0.88);
  backdrop-filter: blur(8px);
}
.lb-img {
  position: absolute;
  inset: 4.5rem 1rem 4rem;
  margin: auto;
  max-width: calc(100% - 2rem);
  max-height: calc(100% - 8.5rem);
  width: auto;
  height: auto;
  object-fit: contain;
  border-radius: 0.9rem;
  animation: lb-in 0.35s var(--ease-out);
}
@keyframes lb-in {
  from { opacity: 0; transform: scale(0.97); }
}
.lb-cap {
  position: absolute;
  inset: auto 1rem 1.25rem;
  text-align: center;
  font-size: 0.95rem;
  color: #f8f0e9;
}
.lb-btn {
  position: absolute;
  display: grid;
  place-items: center;
  width: 2.75rem;
  height: 2.75rem;
  border-radius: 50%;
  color: #f8f0e9;
  background: rgba(255, 255, 255, 0.12);
  transition: background-color 0.2s;
}
.lb-btn:hover { background: rgba(255, 255, 255, 0.24); }
.lb-close { top: 1rem; right: 1rem; }
.lb-prev { top: 50%; left: 0.75rem; translate: 0 -50%; }
.lb-next { top: 50%; right: 0.75rem; translate: 0 -50%; }
</style>
