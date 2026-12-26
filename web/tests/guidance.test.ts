import { describe, expect, it } from 'vitest'
import { castChart } from '@/engine/chart'
import { vimsottari } from '@/engine/dasha'
import { analyseNatal } from '@/engine/promise'
import { DEFAULT_SETTINGS, type BirthInput } from '@/engine/types'
import { collectGlossaryTerms, writeGroundedAnswer } from '@/guidance/grounded'
import { buildEvidencePacket } from '@/guidance/queryRouter'
import { searchClassicalTexts } from '@/guidance/rag'
import { evaluateAllDomains } from '@/guidance/rules'
import { buildBrowserLedger } from '@/guidance/synthesis'
import { loadSwe } from './helpers/swe'

const SAMPLE: BirthInput = {
  name: 'Asha',
  date: '1990-05-12',
  time: '06:00',
  timeZone: 'Asia/Kolkata',
  latitude: 12.2958,
  longitude: 76.6394,
}

describe('server-free browser guidance engine', () => {
  it('BM25 RAG ranks exact classical Parashari sections first', () => {
    const leo = searchClassicalTexts('Leo Lagna yogakaraka Mars', 3)
    expect(leo[0]?.source).toBe('laghu_parashari_functional_rules.md')
    expect(leo[0]?.heading).toContain('Leo Lagna')

    const sade = searchClassicalTexts('Sade Sati Saturn rising peak setting', 3)
    expect(sade[0]?.source).toBe('phaladeepika_gochara_transits.md')
  })

  it('builds 7-layer ledger, rules, enriched packet, and distinct grounded replies', async () => {
    await loadSwe()
    const chart = castChart(SAMPLE, DEFAULT_SETTINGS)
    const dashas = vimsottari(chart.positions.Moon.longitude, chart.jd, DEFAULT_SETTINGS.yearModel, 2)
    const natal = analyseNatal(chart)
    const ledger = buildBrowserLedger(chart, dashas, natal)
    expect(ledger.lagna.sign).toBe('Aries')
    expect(ledger.planets.Moon.sign).toBe('Scorpio')

    const allDomains = evaluateAllDomains(ledger)
    expect(Object.keys(allDomains)).toEqual(['core', 'mind', 'career', 'timing', 'relationships', 'wealth_dharma'])

    const satPacket = buildEvidencePacket('Tell me about Shani in my chart', ledger)
    expect(satPacket.entities.planets).toContain('Saturn')
    expect(satPacket.focused_planets[0]?.planet).toBe('Saturn')

    const marPacket = buildEvidencePacket('When will I get married?', ledger)
    expect(marPacket.intents).toContain('relationships')
    expect(marPacket.intents).toContain('timing')
    expect(marPacket.rag_hits.length).toBeGreaterThanOrEqual(2)

    const satAnswer = writeGroundedAnswer(satPacket, 'traditional')
    const marAnswer = writeGroundedAnswer(marPacket, 'coaching')
    expect(satAnswer).not.toBe(marAnswer)
    expect(satAnswer).toContain('Saturn')
    expect(marAnswer).toContain('House 7')

    const glossary = collectGlossaryTerms(satAnswer)
    expect(glossary.length).toBeGreaterThan(0)
  })
})
