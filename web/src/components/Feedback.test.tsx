import { renderToString } from 'react-dom/server'
import { StaticRouter } from 'react-router'
import { describe, expect, it } from 'vitest'

import { Feedback } from './Feedback'
import { LocaleProvider } from './Locale'

function shownAt(address: string): string {
  return renderToString(
    <StaticRouter location={address}>
      <LocaleProvider initial="en">
        <Feedback />
      </LocaleProvider>
    </StaticRouter>,
  )
}

describe('"Write to us"', () => {
  it.each(['/', '/guide', '/t/1', '/administer'])('is there on %s', (address) => {
    expect(shownAt(address)).toContain('Write to us')
  })

  it.each(['/admin', '/admin/', '/admin/growth'])('is not there on %s', (address) => {
    expect(shownAt(address)).toBe('')
  })
})
