/** The two ways into Telegram, side by side. The handle is spelled out so it can be searched. */

import { BOT_HANDLE, addToChatUrl, openBotUrl } from '../lib/bot'
import { source } from '../lib/source'
import { useT } from './Locale'

export function BotLinks() {
  const t = useT()
  return (
    <div className="actions">
      <a className="button button-large" href={addToChatUrl(source())}>
        {t('bot.addToChat')}
      </a>
      <a className="button button-large button-quiet" href={openBotUrl(source())}>
        {t('bot.open', { handle: `@${BOT_HANDLE}` })}
      </a>
    </div>
  )
}
