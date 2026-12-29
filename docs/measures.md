# Measures

The model has 95 DAX measures, kept in one table called `Key measures`. The code is in [`Key measures.tmdl`](../powerbi/Regional%20Sales.SemanticModel/definition/tables/Key%20measures.tmdl). This page lists what they do, by folder.

Text measures turn a figure into a label such as `$376.41 M`, so every number on the page is live and follows the buttons.

## Filters

| Measure | What it is |
| --- | --- |
| Chosen year | The year on the button, or the latest year when no button is pressed. |
| Months in year |  |
| Metric name |  |
| Metric unit |  |
| Viewing | The period and the regions in view, after security and filters. |

## Base

| Measure | What it is |
| --- | --- |
| Sales value |  |
| Bottle count |  |
| Order count | One order is one store buying on one day. |
| Metric value | The figure picked on the page, before the year and month buttons. |

## Sales

| Measure | What it is |
| --- | --- |
| Net sales | Wholesale value of bottles sold to stores, less returns. |
| Net sales LY | The same months one year earlier. |
| Net sales change % |  |
| Bottles |  |
| Bottles LY |  |
| Bottles change % |  |
| Orders | One order is one store buying on one day. |
| Orders LY |  |
| Orders change % |  |
| Price per bottle |  |
| Price per bottle LY |  |
| Price per bottle change % |  |

## Stores

| Measure | What it is |
| --- | --- |
| Buying stores | Stores with at least one order in the period. |
| Buying stores LY |  |
| Buying stores change % |  |
| Sales per store |  |
| Sales per store LY |  |
| Sales per store change % |  |
| New stores | Bought in the period, not in the same months last year. |
| Stores up | Stores that bought in both years and spent more. |
| Stores down | Stores that bought in both years and spent less. |

## Products

| Measure | What it is |
| --- | --- |
| Products listed | Every product bought since January 2023. |
| Products sold |  |
| Products unsold | Listed, but not bought in the period. |
| Premium sales | Products that average $30 or more a bottle. |
| Everyday sales | Products that average less than $30 a bottle. |

## Leaders

| Measure | What it is |
| --- | --- |
| Top 5 product sales | Blank for every other product. |
| Top 5 product share |  |
| Top 5 store sales | Blank for every other store. |
| Top 5 store share |  |

## Chosen metric

| Measure | What it is |
| --- | --- |
| Value | The picked figure for the chosen year and months. |
| Value total | One total beside the weekly line. |
| Value LY | The same months one year earlier. |
| Value LY total | One total beside the weekly line. |
| Value by week | Every full week of the chosen year, whatever month buttons are pressed. |
| Value by week LY | The same week one year earlier. |
| Months pressed | Month numbers on the pressed buttons, so the line chart can shade them. |
| Value by year | Every year, for the chosen months. |
| Year is complete | 0 when some of the chosen months are not in the data yet. Those years stay out of the average. |
| Top chain | The largest named chain. |
| Top chain value |  |

## Text

| Measure | What it is |
| --- | --- |
| Bottles text |  |
| Net sales text |  |
| Sales per store text |  |
| Orders text |  |
| Bottles change text | Against the same months one year earlier. |
| Buying stores change text | Against the same months one year earlier. |
| Net sales change text | Against the same months one year earlier. |
| Sales per store change text | Against the same months one year earlier. |
| Price per bottle change text | Against the same months one year earlier. |
| Orders change text | Against the same months one year earlier. |
| New stores text |  |
| Buying stores text |  |
| Products listed text |  |
| Products sold text |  |
| Products unsold text |  |
| Stores down text |  |
| Change text |  |
| Same store change text |  |
| Same store change % text |  |
| Stores down share text |  |
| State change text |  |

## Drivers

| Measure | What it is |
| --- | --- |
| Change | Net sales against the same months one year earlier. |
| Volume effect | Change in bottles at last year's average price. |
| Price effect | Price change of products sold in both years, at this year's bottles. |
| Mix effect | The rest: stores buying dearer or cheaper products, and products that are new or gone. |
| Lost stores | Bought in the same months last year, not in the period. |
| New store sales |  |
| Lost store sales LY | What the lost stores bought last year. |
| Same store gains | Added by stores that bought in both years and spent more. |
| Same store losses | Lost by stores that bought in both years and spent less. |
| Same store change | Stores that bought in both years. |
| Same store change % | Growth without the effect of new and lost stores. |
| Stores down share | Of the stores that bought in both years. |
| State change % | Growth of the whole state. Safe to show to every manager. |

## Actions

| Measure | What it is |
| --- | --- |
| Stores to call | The tenth of the falling stores that lost the most sales. |
| Stores to call losses |  |
| Stores to call share | Their share of all sales lost by falling stores. |
| Half won back | A what-if: these stores return half of what they lost. |
| Half won back % |  |
| Call now | Blank for every store but the six that lost the most. |
| Call last year |  |
| Places growing text | Regions that beat last year, or counties when one region is in view. |
| Places label |  |
| Best place | The region with the best growth, or the best of its nine largest counties when one region is in view. |
| Best place growth |  |

## Four worth reading

### Net sales

Wholesale value of bottles sold to stores, less returns.

```dax
VAR y = [Chosen year]
VAR n = [Months in year]
RETURN
    CALCULATE ( [Sales value], 'Date'[Year] = y, TREATAS ( VALUES ( 'Filter month'[Month number] ), 'Date'[Month number] ), 'Date'[Month number] <= n )
```

### Price effect

Price change of products sold in both years, at this year's bottles.

```dax
SUMX (
    VALUES ( Sales[ProductKey] ),
    VAR q1 = [Bottles]
    VAR q0 = [Bottles LY]
    RETURN
        IF ( q1 > 0 && q0 > 0, [Net sales] - q1 * DIVIDE ( [Net sales LY], q0 ) )
)
```

### Stores to call

The tenth of the falling stores that lost the most sales.

```dax
ROUNDUP ( [Stores down] / 10, 0 )
```

### State change %

Growth of the whole state. Safe to show to every manager.

```dax
VAR y = [Chosen year]
VAR n = [Months in year]
VAR a = CALCULATE ( SUM ( 'State benchmark'[StateSalesValue] ), 'Date'[Year] = y, TREATAS ( VALUES ( 'Filter month'[Month number] ), 'Date'[Month number] ), 'Date'[Month number] <= n )
VAR b = CALCULATE ( SUM ( 'State benchmark'[StateSalesValue] ), 'Date'[Year] = y - 1, TREATAS ( VALUES ( 'Filter month'[Month number] ), 'Date'[Month number] ), 'Date'[Month number] <= n )
RETURN
    DIVIDE ( a - b, b )
```
