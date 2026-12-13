"""OHLC Risk Gauge. Python 3.10 or newer."""
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

FIELDS = ['Open','High','Low','Close']
TICKERS = ['SPY','QQQ','TSLA']


def model(df):
    prices = df[FIELDS].astype(float)
    if len(df)<6 or df.index.has_duplicates or not df.index.is_monotonic_increasing:
        raise ValueError('Provide six or more unique dates in increasing order')
    if not np.isfinite(prices.values).all() or (prices<=0).any().any():
        raise ValueError('Missing or invalid prices')
    out = pd.DataFrame(index=df.index)
    out['Score'] = prices.diff().abs().sum(axis=1)
    out['Median'] = out.Score.rolling(5).median()
    out['Signal'] = (out.Score < out.Median).astype(int)
    out['Held'] = out.Signal.shift(1,fill_value=0)
    out['Return'] = prices.Close.pct_change()
    out = out.iloc[4:].copy()
    out.iloc[0,out.columns.get_loc('Return')] = 0
    out['Filtered'] = out.Return*out.Held
    for key,ret in [('Gauge','Filtered'),('Passive','Return')]:
        out[key] = 100*(1+out[ret]).cumprod()
        out[key+' DD'] = out[key]/out[key].cummax()-1
    return out


def inputs(path):
    if path:
        return pd.read_excel(path,index_col=0,sheet_name=TICKERS,engine='openpyxl')
    rng = np.random.default_rng(524)
    result = {}
    for ticker in TICKERS:
        close = 100*np.exp(rng.normal(.00025,.016,1258).cumsum())
        opening = close*np.exp(rng.normal(0,.009,len(close)))
        result[ticker] = pd.DataFrame(dict(Open=opening,High=np.maximum(opening,close)*1.004,
            Low=np.minimum(opening,close)*.996,Close=close),index=pd.bdate_range('2019-08-19',periods=len(close)))
    return result


def replay(data):
    results, rows = {}, []
    for name in TICKERS:
        df = data[name]
        audit = df.shape[1]>=16 and df.columns[14]=='Index'
        if audit:
            last = df.iloc[:,14].last_valid_index()
            if last is None:
                raise ValueError('Save calculated Excel values before running')
            if last!=df.index[-1]:
                print(name,'stops at last calculated index',last)
            df = df.loc[:last]
        o = model(df)
        if audit:
            for col,key in [(11,'Score'),(12,'Median'),(14,'Gauge'),(15,'Passive')]:
                np.testing.assert_allclose(o[key],df.iloc[4:,col].astype(float),rtol=0,atol=1e-7)
            np.testing.assert_allclose(o.Filtered.iloc[1:],df.iloc[5:,13].astype(float),rtol=0,atol=1e-10)
        assert o.Held.iloc[1:].tolist()==o.Signal.iloc[:-1].tolist()
        assert not o.Signal[o.Score==o.Median].any()
        results[name] = o
        r = o.iloc[1:]
        rows.append([name,o.index[0],o.index[-1],len(r),int(r.Held.sum()),r.Held.mean(),
                     o.Gauge.iloc[-1]/100-1,o.Passive.iloc[-1]/100-1,o['Gauge DD'].min(),o['Passive DD'].min(),
                     r.Return[r.Held==1].std(),r.Return[r.Held==0].std()])
    summary = pd.DataFrame(rows,columns=['Symbol','Start','End','Sessions','Invested','Exposure',
        'Gauge return','Passive return','Gauge DD','Passive DD','In volatility','Out volatility']).set_index('Symbol')
    return results,summary


def report(results,summary,label):
    navy, teal = '#193650','#007F77'
    fig,axes = plt.subplots(3,2,figsize=(13,10))
    fig.subplots_adjust(top=.83,bottom=.1,left=.095,right=.96,wspace=.20,hspace=.45)
    fig.text(.06,.93,'OHLC Risk Gauge',fontsize=26,weight='bold',color=navy)
    fig.text(.06,.89,label+'    /    PRICE RETURNS    /    '+str(summary.Start.min().year)+' – '+str(summary.End.max().year),
             color=navy,weight='bold')
    fig.text(.72,.93,'━  Gauge',color=teal,weight='bold',fontsize=13)
    fig.text(.84,.93,'━  Passive',color=navy,weight='bold',fontsize=13)
    for i,(name,o) in enumerate(results.items()):
        for j,title in enumerate(['Growth of 100','Drawdown (%)']):
            ax = axes[i,j]
            ax.set_title(name+'   /   '+title,loc='left',color=navy,weight='bold')
            for key,color in [('Passive',navy),('Gauge',teal)]:
                y = o[key+' DD']*100 if j else o[key]
                ax.plot(o.index,y,color=color,lw=1.35)
            ax.spines[:].set_visible(False)
            ax.tick_params(length=0,labelsize=9)
            ax.grid(axis='y',alpha=.2)
    fig.text(.06,.03,'Independent simulations with separate scales. Zero cash yield. Dividends, fees and slippage excluded.',color=navy)
    fig.savefig('risk_gauge.png',dpi=150)
    plt.close(fig)
    with pd.ExcelWriter('Risk_Gauge_Review.xlsx',engine='xlsxwriter',datetime_format='yyyy-mm-dd') as writer:
        book = writer.book
        for name,frame in {'Summary':summary,**results}.items():
            frame.to_excel(writer,sheet_name=name)
            sheet = writer.sheets[name]
            sheet.freeze_panes(1,1)
            sheet.set_column(0,0,16)
            for j,col in enumerate(frame.columns,1):
                pattern = '0.00%' if col in ('Exposure','Return','Filtered') or col.endswith(('return','DD','volatility')) else '#,##0.00'
                sheet.set_column(j,j,18,book.add_format({'num_format':pattern}))
            if name=='Summary':
                sheet.write('A7',label)
                sheet.write('A8','In and Out volatility measure daily sample standard deviation on invested and skipped sessions.')
                sheet.insert_image('A10','risk_gauge.png',{'x_scale':.53,'y_scale':.53})
    summary.to_csv('summary.csv')


if __name__=='__main__':
    path = sys.argv[1] if len(sys.argv)>1 else None
    results, summary = replay(inputs(path))
    print(summary.T.to_string())
    report(results,summary,'LOCAL DATA' if path else 'SYNTHETIC DEMO')
