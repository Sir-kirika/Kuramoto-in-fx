//+------------------------------------------------------------------+
//|                                                kuramoto test.mq5 |
//|                                  Copyright 2024, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2024, MetaQuotes Ltd."
#property link      "https://www.mql5.com"
#property version   "1.00"


#resource "\\Indicators\\Kuramoto_Rolling_rawmql.ex5"
string indi1 = "::Indicators\\Kuramoto_Rolling_rawmql.ex5";
#resource "\\Indicators\\Kuramoto_Equilized_rawmql.ex5"
string indi2 = "::Indicators\\Kuramoto_Equilized_rawmql.ex5";
#include <Trade/Trade.mqh>
CTrade trade;
input string   abt                ="--------------EA SETTINGS--------------";
input string       Tradecomment     =__FILE__;
input int          magicnum         =1234;
enum indiUse{rolling,equilizes};
enum slmode{swing,atr};
enum exmode{barmode,slmde};
input exmode exitMode = 0;
////input indiUse USE_K = 0;
input double lotsiz = .01;

input bool trail_ = 0;
input double trailing = 200;
input slmode Sl_mode = 0;
input double atrmult = 3;
input double RR = 2;
input int periodAtr = 21;
//input group "rolling"
//input int WindowSize_      = 20;
//input int NormalizePeriod_ = 20;
//input double threshold = .6;
//input double bullbias = .2;
//input double sellbias = -.3;

input group "equilized"
input int WindowSize_2      = 370;
input double threshold2 = .9;
input double bullbias = .2;
input double sellbias = -.2;

input int aligned = 0;



struct trdManager{ 
   ulong tickett;
   double entry;
   double sl;
   int typ;
   trdManager() : tickett(0){}; //constructor for default innitialise
};

static trdManager runstring[];

int handle,handleAtr;
//+------------------------------------------------------------------+
//| Expert initialization function                                   |
//+------------------------------------------------------------------+
int OnInit()
  {
//---
   string pairs[] = {"XAUUSD", "EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"};
   for(int i = 0; i < ArraySize(pairs); i++)
      SymbolSelect(pairs[i], true);

  //handle = iCustom(_Symbol,_Period,indi1,WindowSize_,NormalizePeriod_,threshold);   
  handle = iCustom(_Symbol,_Period,indi2,WindowSize_2,threshold2,bullbias,sellbias);
  if(exitMode==1 && Sl_mode==atr)
  handleAtr = iATR(_Symbol,_Period,periodAtr);
   return(INIT_SUCCEEDED);
  }
//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
//---
   
  }
//+------------------------------------------------------------------+
//| Expert tick function                                             |
//+------------------------------------------------------------------+
void OnTick()
  {
//---      
   
   static bool logged=false;
   static datetime mktopen=0,mktclose=0;  
   if(isNewDay()){isMarketOpen(_Symbol,mktopen,mktclose);logged=false;}
   if(!(mktopen<TimeCurrent() && mktclose>TimeCurrent())){
   if(!logged){
   PrintFormat("MARKET CLOSED- openT %s - closeT %s vs currentT: %s", TimeToString(mktopen), TimeToString(mktclose),TimeToString(TimeCurrent())); 
   logged = true;}
   return;
   }
   
   if(logged)
      logged=false;
 
 
    trail();
    ckeckexist();
    if(!isNewBar())return;
    if(exitMode==0)closeRunning();
    
    double line[];ArraySetAsSeries(line,true);
    if(CopyBuffer(handle,0,1,aligned+1,line)<aligned+1)return;    
    for(int i=0;i<aligned;i++)
    if(line[i]<line[i+1])return;
    
    double signal = ReadIndicator(handle,2,1);
    if(signal==EMPTY_VALUE||signal==2)return;
    double close[];
    CopyClose(_Symbol,_Period, 1, 1, close);
    double open[];
    CopyOpen(_Symbol,_Period, 1, 1, open);    

    //ENUM_ORDER_TYPE bias = close[0]>open[0]? ORDER_TYPE_BUY:ORDER_TYPE_SELL;
    ENUM_ORDER_TYPE bias = signal==0? ORDER_TYPE_SELL:ORDER_TYPE_BUY;
    ulong tiko;double sldist,entry;
    if(!tradeMarket(bias,lotsiz,0,0,Tradecomment,tiko,sldist,entry))return;
    int s=ArraySize(runstring);
    ArrayResize(runstring,s+1);
    runstring[s].tickett=tiko;
    runstring[s].entry=entry;
    runstring[s].typ = (int)bias;
  }
  
void closeRunning()
{
  for(int i=ArraySize(runstring)-1;i>=0;i--)
  if(PositionSelectByTicket(runstring[i].tickett))
  trade.PositionClose(runstring[i].tickett);
}
  
bool isNewDay()
{
 static datetime stat = 0;
 if(stat>=iTime(_Symbol,PERIOD_D1,0))return false;
 stat=iTime(_Symbol,PERIOD_D1,0);
 return true;
}
bool isMarketOpen(string symbol,datetime &StatT,datetime &EndT) 
  { 
   datetime date_from;  // session start time 
   datetime date_to;    // session end time 
   MqlDateTime dt;
   if(!TimeToStruct(TimeCurrent(),dt))return false;
   ENUM_DAY_OF_WEEK dow = (ENUM_DAY_OF_WEEK) dt.day_of_week;
   
   if(!SymbolInfoSessionTrade(symbol, dow, 0, date_from, date_to)) 
     { 
      Print("SymbolInfoSessionTrade() failed. Error ", GetLastError()); 
      return false; 
     } 
      
   date_from = StringToTime(TimeToString(TimeCurrent(),TIME_DATE) +" "+TimeToString(date_from, TIME_MINUTES));
   date_to = StringToTime(TimeToString(TimeCurrent(),TIME_DATE) +" "+TimeToString(date_to, TIME_MINUTES));
   if(date_from==date_to)date_to+=PeriodSeconds(PERIOD_D1);
   StatT = date_from;
   EndT = date_to;
//--- create the week day name from the enumeration constant 
   string week_day=EnumToString(dow); 
   if(week_day.Lower()) 
      week_day.SetChar(0, ushort(week_day.GetChar(0)-32)); 
   PrintFormat("MARKET CLOSED- %-10s openT %s - closeT %s vs currentT: %s", week_day, TimeToString(date_from), TimeToString(date_to),TimeToString(TimeCurrent())); 
   return date_from<TimeCurrent() && date_to>TimeCurrent();   
  }
  


void trail()
{
 if(exitMode==0 || !trail_)return;
   double Ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double Bid=SymbolInfoDouble(_Symbol,SYMBOL_BID); 
  for(int i=0;i<ArraySize(runstring);i++)
    {
     if(!PositionSelectByTicket(runstring[i].tickett))continue;
     double sl = PositionGetDouble(POSITION_SL);
     double pnts = trailing*_Point;
     if(runstring[i].typ==0 && Bid-sl<pnts)continue;
     if(runstring[i].typ==1 && sl-Ask<pnts)continue;
     double nwsl = runstring[i].typ==0? Bid-pnts : Ask + pnts;
     if(MathAbs(nwsl-sl)<2*_Point)continue;
     trade.PositionModify(runstring[i].tickett,nwsl,PositionGetDouble(POSITION_TP));    
   }
}

void ckeckexist()
{
  for(int i=ArraySize(runstring)-1;i>=0;i--)
    {
     if(PositionSelectByTicket(runstring[i].tickett))continue;
     for(int j=i;j<ArraySize(runstring)-1;j++)
       runstring[j]=runstring[j+1];
     int s=ArraySize(runstring);
     ArrayResize(runstring,s-1);
    }

}
double ReadIndicator(int handle_, int buffer, int shift)
{
  double x[1];
  if (CopyBuffer(handle_, buffer, shift, 1, x)<1) return 0;
  return x[0];
}
//+------------------------------------------------------------------+
bool isNewBar()
{
   static datetime dt=0;
   if(dt>=iTime(_Symbol,_Period,0))return false;
   dt=iTime(_Symbol,_Period,0);
   return true;
}

 //+------------------------------------------------------------------+ 
//| convert numeric response codes to string mnemonics               | 
//+------------------------------------------------------------------+ 
string GetRetcodeID(int retcode) 
  { 
   switch(retcode) 
     { 
      case 10004: return("TRADE_RETCODE_REQUOTE");             break; 
      case 10006: return("TRADE_RETCODE_REJECT");              break; 
      case 10007: return("TRADE_RETCODE_CANCEL");              break; 
      case 10008: return("TRADE_RETCODE_PLACED");              break; 
      case 10009: return("TRADE_RETCODE_DONE");                break; 
      case 10010: return("TRADE_RETCODE_DONE_PARTIAL");        break; 
      case 10011: return("TRADE_RETCODE_ERROR");               break; 
      case 10012: return("TRADE_RETCODE_TIMEOUT");             break; 
      case 10013: return("TRADE_RETCODE_INVALID");             break; 
      case 10014: return("TRADE_RETCODE_INVALID_VOLUME");      break; 
      case 10015: return("TRADE_RETCODE_INVALID_PRICE");       break; 
      case 10016: return("TRADE_RETCODE_INVALID_STOPS");       break; 
      case 10017: return("TRADE_RETCODE_TRADE_DISABLED");      break; 
      case 10018: return("TRADE_RETCODE_MARKET_CLOSED");       break; 
      case 10019: return("TRADE_RETCODE_NO_MONEY");            break; 
      case 10020: return("TRADE_RETCODE_PRICE_CHANGED");       break; 
      case 10021: return("TRADE_RETCODE_PRICE_OFF");           break; 
      case 10022: return("TRADE_RETCODE_INVALID_EXPIRATION");  break; 
      case 10023: return("TRADE_RETCODE_ORDER_CHANGED");       break; 
      case 10024: return("TRADE_RETCODE_TOO_MANY_REQUESTS");   break; 
      case 10025: return("TRADE_RETCODE_NO_CHANGES");          break; 
      case 10026: return("TRADE_RETCODE_SERVER_DISABLES_AT");  break; 
      case 10027: return("TRADE_RETCODE_CLIENT_DISABLES_AT");  break; 
      case 10028: return("TRADE_RETCODE_LOCKED");              break; 
      case 10029: return("TRADE_RETCODE_FROZEN");              break; 
      case 10030: return("TRADE_RETCODE_INVALID_FILL");        break; 
      case 10031: return("TRADE_RETCODE_CONNECTION");          break; 
      case 10032: return("TRADE_RETCODE_ONLY_REAL");           break; 
      case 10033: return("TRADE_RETCODE_LIMIT_ORDERS");        break; 
      case 10034: return("TRADE_RETCODE_LIMIT_VOLUME");        break; 
      case 10035: return("TRADE_RETCODE_INVALID_ORDER");       break; 
      case 10036: return("TRADE_RETCODE_POSITION_CLOSED");     break; 
      default: 
         return("TRADE_RETCODE_UNKNOWN="+IntegerToString(retcode)); 
         break; 
     } 
//--- 
  }
  
  
 
bool tradeMarket(ENUM_ORDER_TYPE dir,double lots_,double sl,double tp,string comment_,ulong &ticket,double &sldist,double &entry)
{      
   double Ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);
   double Bid=SymbolInfoDouble(_Symbol,SYMBOL_BID); 
   double price = dir==0? Ask : Bid;  
   double mult = dir==0? atrmult*-1 : atrmult;
   sl=exitMode == 0? 0 : Sl_mode == 0? prevSwing(dir) : price+ReadIndicator(handleAtr,0,0)*mult;
   if(sl==price)return false;
   entry=price;
   sldist = MathAbs(price-sl);
   tp=exitMode == 0? 0 : dir==0? price+sldist*RR : price-sldist*RR; 
   if(!CheckLots(lots_))return false;
   if(!checkvalidity(sl,tp,lots_,dir))return false;   
   trade.PositionOpen(_Symbol,dir,lots_,price,sl,tp,comment_);    
   int counter = 500; //millis   
   Print("Trade Placed Waiting for Broker Response ...");
   while (true)
   {
      if (trade.ResultRetcode() == TRADE_RETCODE_DONE && trade.ResultOrder() > 0)
      {
         Print("Trade Confirmed: Order#", trade.ResultOrder());
         break;
      }
      
      if(counter<=0){      
      Print("Response Time out... "__FUNCTION__," Line ",__LINE__);break;}
      Sleep(100);
      counter-=100;
   }   
//+------------------------------------------------------------------+*/
  if(trade.ResultRetcode()!=TRADE_RETCODE_DONE)
        {
         Print(trade.ResultDeal()," Failed to open  TRADE:",
               " result:",(string)trade.ResultRetcode()+":",trade.ResultRetcodeDescription());
         return false;
        }             
   ticket =  trade.ResultOrder();
   return true;
} 

double prevSwing(int dir)
{
  MqlRates rates[];ArraySetAsSeries(rates,true);
  CopyRates(_Symbol,_Period,0,WindowSize_2,rates);
  for(int i=1;i<WindowSize_2-2;i++)
    {
     if(dir==0 && rates[i].low>rates[i+1].low && rates[i+2].low>rates[i+1].low)return rates[i+1].low;
     else if(dir==1 && rates[i].high<rates[i+1].high && rates[i+2].high<rates[i+1].high)return rates[i+1].high;
    }
  return 0;
}
//+------------------------------------------------------------------+
//|Normalise the lots prevent erros                                  |
//+------------------------------------------------------------------+
bool CheckLots(double &lots)
{
   double min  = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   double max  = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   double step = SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);   
   if(lots<min){lots = min;return true; }
   if(lots>max){lots = max;return true;}
   
   lots = (int)MathRound(lots/step) * step;
   return true;
}


bool checkvalidity(double SL, double TP,double LOTS,ENUM_ORDER_TYPE CMD)
{
 if(PositionsTotal()>AccountInfoInteger(ACCOUNT_LIMIT_ORDERS) && AccountInfoInteger(ACCOUNT_LIMIT_ORDERS)==0)return false;     
   if(LOTS<SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN))
      LOTS=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
   if(LOTS>SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX))
      LOTS=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
   //LOTS=MathMin(MathMax(MathRound(LOTS/SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP))*SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)),SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX));
   double PRICE = SymbolInfoDouble(_Symbol,CMD==ORDER_TYPE_SELL?SYMBOL_BID:SYMBOL_ASK);
   double calcMargin=0;
   bool succes = OrderCalcMargin(CMD,_Symbol,LOTS+SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),PRICE,calcMargin);
   if (!succes){
      Print(__FUNCTION__, ": OrderCalcMargin failed. Error: ", GetLastError()," LOTS: ",LOTS+SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN));
      Print(__FUNCTION__, ": MinLot=",SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN), " MaxLot=", SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX), " Step=", SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP), " LOTS=", LOTS);
      return false;}
   
   if((AccountInfoDouble(ACCOUNT_MARGIN_FREE)<=SymbolInfoDouble(_Symbol,SYMBOL_MARGIN_INITIAL)*LOTS+SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)) ||
      (succes && calcMargin <= SymbolInfoDouble(_Symbol,SYMBOL_MARGIN_INITIAL)*SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)))
     {
      Print(__FUNCTION__," Not enough free margin. Required: ",__LINE__," ERROR: ",GetLastError());
      Sleep(1000);
      return false;
     }  
   double minStops = SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL) * _Point;
   double PRICEE = SymbolInfoDouble(_Symbol,CMD==ORDER_TYPE_BUY?SYMBOL_BID:SYMBOL_ASK);  
   if((CMD==ORDER_TYPE_BUY && ((SL>0 && PRICEE-SL<minStops)   || (TP>0&&TP-PRICEE<minStops))) ||
     (CMD==ORDER_TYPE_SELL && ((TP>0 && PRICEE-TP<minStops)   || (SL>0&&SL-PRICEE<minStops)))){       
      Print(__FUNCTION__," ",__LINE__," ERROR: ",GetLastError());
      Print(__FUNCTION__, ": Invalid SL/TP distance. Required min: ", SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL), " points");
      Print("Details: Price=", PRICE, " SL=", SL, " TP=", TP, " CMD=", EnumToString(CMD));
      return false;
     }
   return true;
}
//+------------------------------------------------------------------+
