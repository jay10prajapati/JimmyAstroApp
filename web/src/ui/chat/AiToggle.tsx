// Chat AI on/off control. Default is off so local testing does not spend model calls.
// SPDX-License-Identifier: AGPL-3.0-or-later
import { useT } from '@/i18n'
import { updateSettings, useSettings } from '@/state/settings'
import { SegmentedControl } from '@/ui/components/SegmentedControl'

export function AiToggle({ labelledBy }: { labelledBy?: string }) {
  const { t } = useT()
  const { aiEnabled } = useSettings()
  return (
    <SegmentedControl
      aria-label={labelledBy ? undefined : t('chat.ai')}
      aria-labelledby={labelledBy}
      fullWidth
      className="sm:max-w-xs"
      value={aiEnabled ? 'on' : 'off'}
      onValueChange={(value) => updateSettings({ aiEnabled: value === 'on' })}
      options={[
        { value: 'off', label: t('chat.aiOff') },
        { value: 'on', label: t('chat.aiOn') },
      ]}
    />
  )
}
