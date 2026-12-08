import { useEffect, useState } from 'react'
import { getItemLots, getSearchHistory, itemIconUrl } from './api'
import './Auction.css'

const REGIONS = ['RU', 'EU', 'NA', 'SEA', 'NEA']

function formatPrice(value) {
  if (value === null || value === undefined || Number(value) === 0) return '—'
  return Number(value).toLocaleString('ru-RU')
}

function formatDate(value) {
  if (!value) return '—'
  const date = new Date(value)
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString('ru-RU')
}

export default function AuctionPage() {
  const [name, setName] = useState('')
  const [region, setRegion] = useState('EU')
  const [item, setItem] = useState(null)
  const [lots, setLots] = useState([])
  const [total, setTotal] = useState(0)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [iconError, setIconError] = useState(false)

  useEffect(() => {
    getSearchHistory()
      .then((data) => setHistory(data.items || []))
      .catch(() => {})
  }, [])

  function refreshHistory() {
    getSearchHistory()
      .then((data) => setHistory(data.items || []))
      .catch(() => {})
  }

  async function runSearch(query, selectedRegion) {
    const trimmed = query.trim()

    if (!trimmed) {
      setItem(null)
      setLots([])
      setTotal(0)
      setError('Введите название предмета')
      return
    }

    setLoading(true)
    setError('')
    setItem(null)
    setLots([])
    setTotal(0)
    setIconError(false)

    try {
      const result = await getItemLots(trimmed, selectedRegion)
      setItem(result.item)
      setLots(result.lots || [])
      setTotal(result.total || 0)
    } catch (searchError) {
      setError(
        searchError.status === 404
          ? 'Предмет или лоты не найдены'
          : searchError.message || 'Не удалось получить лоты',
      )
    } finally {
      setLoading(false)
      refreshHistory()
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    runSearch(name, region)
  }

  function handleRegionChange(event) {
    setRegion(event.target.value)
    setItem(null)
    setLots([])
    setTotal(0)
    setError('')
    setIconError(false)
  }

  function handleHistoryClick(entry) {
    setName(entry.query)
    setRegion(entry.region)
    runSearch(entry.query, entry.region)
  }

  const badge =
    item?.name?.replace(/[«»"]/g, '').trim().charAt(0).toUpperCase() || '?'

  return (
    <main className="auction-page">
      <section className="panel">
        <p className="eyebrow">Stalcraft auction</p>
        <h1>Лоты по предмету</h1>
        <p className="muted">Введите название предмета и выберите регион.</p>

        <form className="search-form" onSubmit={handleSubmit}>
          <label className="name-field">
            Название предмета
            <input
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Flare или «Вспышка»"
              autoFocus
            />
          </label>

          <label className="region-field">
            Регион
            <select value={region} onChange={handleRegionChange}>
              {REGIONS.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </select>
          </label>

          <button type="submit" disabled={loading}>
            {loading ? 'Загрузка...' : 'Показать лоты'}
          </button>
        </form>

        {error && <p className="message error">{error}</p>}

        {history.length > 0 && (
          <div className="history">
            <span className="history-label">Недавние запросы</span>
            <div className="history-list">
              {history.map((entry) => (
                <button
                  type="button"
                  className="history-chip"
                  key={entry.id}
                  title={entry.query}
                  onClick={() => handleHistoryClick(entry)}
                >
                  {entry.icon ? (
                    <img src={itemIconUrl(entry.icon)} alt="" />
                  ) : (
                    <span className="history-dot" />
                  )}
                  <span className="history-name">{entry.item_name || entry.query}</span>
                  <span className="history-region">{entry.region}</span>
                </button>
              ))}
            </div>
          </div>
        )}
      </section>

      {item && (
        <>
          <section className="panel item-card">
            <div className="item-badge">
              {item.icon && !iconError ? (
                <img
                  src={itemIconUrl(item.icon)}
                  alt={item.name}
                  onError={() => setIconError(true)}
                />
              ) : (
                badge
              )}
            </div>
            <div>
              <p className="item-id">{item.id}</p>
              <h2>{item.name}</h2>
              <span className="item-color">{item.color || '—'}</span>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header">
              <h2>Активные лоты</h2>
              <span className="muted small">Найдено: {total}</span>
            </div>

            {lots.length === 0 ? (
              <p className="muted">Активных лотов нет.</p>
            ) : (
              <div className="lots-list">
                {lots.map((lot, index) => (
                  <article className="lot-row" key={`${lot.startTime}-${index}`}>
                    <div>
                      <p className="lot-price">
                        {formatPrice(lot.buyoutPrice || lot.startPrice)}
                      </p>
                      <span className="lot-label">цена</span>
                    </div>
                    <div className="lot-info">
                      <span>Кол-во: {lot.amount ?? '—'}</span>
                      <span>Создан: {formatDate(lot.startTime)}</span>
                      <span>До: {formatDate(lot.endTime)}</span>
                    </div>
                  </article>
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </main>
  )
}
