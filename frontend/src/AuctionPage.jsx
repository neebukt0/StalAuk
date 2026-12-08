import { useEffect, useState } from 'react'
import {
  getAuctionRegions,
  getItemHistory,
  getItemLots,
  getRegionAuction,
  getRegionItems,
} from './api'
import './Auction.css'

const SORT_OPTIONS = [
  { value: 'time_created', label: 'Время создания' },
  { value: 'time_left', label: 'Осталось времени' },
  { value: 'current_price', label: 'Текущая цена' },
  { value: 'buyout_price', label: 'Цена выкупа' },
]

function formatDate(value) {
  if (!value) return '-'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('ru-RU')
}

function formatPrice(value) {
  if (value === null || value === undefined || Number(value) === 0) return '—'
  return Number(value).toLocaleString('ru-RU')
}

function lotPrice(lot) {
  return lot.currentPrice ?? lot.startPrice ?? 0
}

export default function AuctionPage() {
  const [regions, setRegions] = useState([])
  const [region, setRegion] = useState('EU')
  const [items, setItems] = useState([])
  const [itemsTotal, setItemsTotal] = useState(0)
  const [itemSearch, setItemSearch] = useState('')
  const [selectedItem, setSelectedItem] = useState('')
  const [itemOffset, setItemOffset] = useState(0)
  const [itemsLoading, setItemsLoading] = useState(false)

  const [sort, setSort] = useState('time_created')
  const [order, setOrder] = useState('asc')
  const [lotsLimit, setLotsLimit] = useState(20)

  const [overview, setOverview] = useState(null)
  const [lotsData, setLotsData] = useState(null)
  const [historyData, setHistoryData] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getAuctionRegions()
      .then((data) => {
        if (!active) return
        setRegions(Array.isArray(data) ? data : [])
      })
      .catch(() => {
        if (!active) return
        setRegions([
          { id: 'RU', name: 'RUSSIA' },
          { id: 'EU', name: 'EUROPE' },
          { id: 'NA', name: 'NORTH AMERICA' },
          { id: 'SEA', name: 'SOUTHEAST ASIA' },
          { id: 'NEA', name: 'NORTHEAST ASIA' },
        ])
      })
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    let active = true
    setItemsLoading(true)
    getRegionItems(region, { offset: itemOffset, limit: 40 })
      .then((data) => {
        if (!active) return
        setItems(data.items || [])
        setItemsTotal(data.total || 0)
      })
      .catch((err) => {
        if (!active) return
        setItems([])
        setItemsTotal(0)
        setError(err.message)
      })
      .finally(() => {
        if (active) setItemsLoading(false)
      })
    return () => {
      active = false
    }
  }, [region, itemOffset])

  function loadOverview(currentRegion = region) {
    setLoading(true)
    setError('')
    setLotsData(null)
    setHistoryData(null)
    setSelectedItem('')
    getRegionAuction(currentRegion, {
      item_limit: 10,
      limit: lotsLimit,
      sort,
      order,
      additional: false,
    })
      .then((data) => setOverview(data))
      .catch((err) => {
        setOverview(null)
        setError(err.message)
      })
      .finally(() => setLoading(false))
  }

  function loadItem(itemId = selectedItem, currentRegion = region) {
    const id = (itemId || '').trim()
    if (!id) {
      setError('Введите ID предмета')
      return
    }

    setLoading(true)
    setError('')
    Promise.all([
      getItemLots(currentRegion, id, { limit: lotsLimit, sort, order, additional: false }),
      getItemHistory(currentRegion, id, { limit: 20, additional: false }),
    ])
      .then(([lots, history]) => {
        setLotsData(lots)
        setHistoryData(history)
        setOverview(null)
      })
      .catch((err) => {
        setLotsData(null)
        setHistoryData(null)
        setError(err.message)
      })
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadOverview(region)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [region])

  const filteredItems = items.filter((item) => {
    const q = itemSearch.trim().toLowerCase()
    if (!q) return true
    return (
      item.id?.toLowerCase().includes(q) ||
      item.name?.toLowerCase().includes(q)
    )
  })

  return (
      <main className="auction-page">
        <section className="panel">
          <div className="panel-header">
            <div>
              <p className="eyebrow">Stalcraft auction</p>
              <h1>Аукцион</h1>
              <p className="muted">Просмотр активных лотов и истории цен по регионам.</p>
            </div>
          </div>

          <div className="controls">
            <label>
              Регион
              <select value={region} onChange={(e) => { setRegion(e.target.value); setItemOffset(0); }}>
                {(regions.length ? regions : [{ id: region, name: region }]).map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.id} {r.name ? `— ${r.name}` : ''}
                  </option>
                ))}
              </select>
            </label>

            <label>
              ID предмета
              <input
                value={selectedItem}
                onChange={(e) => setSelectedItem(e.target.value)}
                placeholder="например y1q9"
              />
            </label>

            <label>
              Сортировка
              <select value={sort} onChange={(e) => setSort(e.target.value)}>
                {SORT_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Порядок
              <select value={order} onChange={(e) => setOrder(e.target.value)}>
                <option value="asc">По возрастанию</option>
                <option value="desc">По убыванию</option>
              </select>
            </label>

            <label>
              Лимит
              <select value={lotsLimit} onChange={(e) => setLotsLimit(Number(e.target.value))}>
                {[10, 20, 50, 100].map((value) => (
                  <option key={value} value={value}>
                    {value}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div className="actions">
            <button type="button" onClick={() => loadOverview(region)} disabled={loading}>
              Обзор региона
            </button>
            <button type="button" className="secondary" onClick={() => loadItem()} disabled={loading}>
              Найти предмет
            </button>
          </div>

          {error && <p className="message error">{error}</p>}
        </section>

        <div className="auction-grid">
          <section className="panel">
            <div className="panel-header row">
              <h2>Предметы региона</h2>
              <span className="muted small">{itemsTotal ? `${itemsTotal} всего` : ''}</span>
            </div>
            <label>
              Поиск по названию / ID
              <input
                value={itemSearch}
                onChange={(e) => setItemSearch(e.target.value)}
                placeholder="Фильтр по текущей странице"
              />
            </label>
            <div className="items-list">
              {itemsLoading && <p className="muted">Загрузка предметов...</p>}
              {!itemsLoading && filteredItems.length === 0 && (
                <p className="muted">Нет предметов.</p>
              )}
              {filteredItems.map((item) => (
                <button
                  type="button"
                  key={item.id}
                  className={`item-row ${selectedItem === item.id ? 'active' : ''}`}
                  onClick={() => {
                    setSelectedItem(item.id)
                    loadItem(item.id, region)
                  }}
                >
                  <span className="item-id">{item.id}</span>
                  <span className="item-name">{item.name || item.id}</span>
                </button>
              ))}
            </div>
            <div className="actions">
              <button
                type="button"
                className="secondary"
                disabled={itemOffset === 0 || itemsLoading}
                onClick={() => setItemOffset((v) => Math.max(0, v - 40))}
              >
                Назад
              </button>
              <button
                type="button"
                className="secondary"
                disabled={itemsLoading || itemOffset + 40 >= itemsTotal}
                onClick={() => setItemOffset((v) => v + 40)}
              >
                Далее
              </button>
            </div>
          </section>

          <section className="panel">
            <div className="panel-header row">
              <h2>
                {lotsData
                  ? `Лоты: ${lotsData.item?.name || lotsData.item?.id || selectedItem}`
                  : overview
                    ? `Обзор региона ${overview.region}`
                    : 'Лоты'}
              </h2>
              {loading && <span className="muted small">Загрузка...</span>}
            </div>

            {overview && (
              <p className="muted small">
                Проверено предметов: {overview.items_requested}. Найдено лотов: {overview.total}.
              </p>
            )}

            {overview?.errors?.length > 0 && (
              <p className="message error">
                Ошибки по предметам: {overview.errors.map((e) => e.item).join(', ')}
              </p>
            )}

            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Предмет</th>
                    <th>Кол-во</th>
                    <th>Старт. цена</th>
                    <th>Выкуп</th>
                    <th>Создан</th>
                    <th>Истекает</th>
                  </tr>
                </thead>
                <tbody>
                  {(lotsData?.lots || overview?.lots || []).map((lot, index) => (
                    <tr key={`${lot.itemId || lot.item?.id || 'lot'}-${lot.startTime}-${index}`}>
                      <td>
                        <div className="lot-item">
                          <span className="item-name">
                            {lot.item?.name ||
                              lotsData?.item?.name ||
                              lot.itemId ||
                              lot.item?.id ||
                              '-'}
                          </span>
                          <span className="muted small">{lot.itemId || lot.item?.id}</span>
                        </div>
                      </td>
                      <td>{lot.amount ?? '-'}</td>
                      <td>{formatPrice(lotPrice(lot))}</td>
                      <td>{formatPrice(lot.buyoutPrice)}</td>
                      <td>{formatDate(lot.startTime)}</td>
                      <td>{formatDate(lot.endTime)}</td>
                    </tr>
                  ))}
                  {!loading && (lotsData?.lots || overview?.lots || []).length === 0 && (
                    <tr>
                      <td colSpan="6" className="muted">
                        Нет лотов. Выберите предмет или загрузите обзор региона.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </div>

        {historyData && (
          <section className="panel">
            <div className="panel-header row">
              <h2>История цен: {historyData.item?.name || historyData.item?.id}</h2>
              <span className="muted small">Записей: {historyData.total}</span>
            </div>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    <th>Цена</th>
                    <th>Кол-во</th>
                    <th>Время</th>
                  </tr>
                </thead>
                <tbody>
                  {(historyData.prices || []).map((entry, index) => (
                    <tr key={`${entry.time}-${index}`}>
                      <td>{formatPrice(entry.price)}</td>
                      <td>{entry.amount ?? '-'}</td>
                      <td>{formatDate(entry.time)}</td>
                    </tr>
                  ))}
                  {(historyData.prices || []).length === 0 && (
                    <tr>
                      <td colSpan="3" className="muted">История пуста.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </section>
        )}
      </main>
  )
}
