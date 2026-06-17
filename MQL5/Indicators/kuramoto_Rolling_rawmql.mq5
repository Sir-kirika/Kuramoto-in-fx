//+------------------------------------------------------------------+
//|                                           Kuramoto_Equilized.mq5 |
//|                                  Copyright 2024, MetaQuotes Ltd. |
//|                                             https://www.mql5.com |
//+------------------------------------------------------------------+
#property copyright "Copyright 2024, MetaQuotes Ltd."
#property link      "https://www.mql5.com"
#property version   "1.00"
#property indicator_separate_window
#property indicator_minimum 0
#property indicator_maximum 1
#property indicator_buffers 3
#property indicator_plots   3
//--- plot r_t
#property indicator_label1  "r_t"
#property indicator_type1   DRAW_COLOR_LINE
#property indicator_color1  clrRed,clrLime
#property indicator_style1  STYLE_SOLID
#property indicator_width1  1

#property indicator_label2  "sig"
#property indicator_type2   DRAW_NONE

input int WindowSize_      = 20;
int NumPoints_       = 1;
input int NormalizePeriod_ = 20;
input double threshold = .6;
double exitBuffer = .05;


//--- indicator buffers
double         r_tBuffer[];
double         r_tColors[];
double         sigBuffer[];


string pairs[], tempPair[]= {
"XAUUSD", "EURUSD", "USDJPY", "GBPUSD", "AUDUSD", "USDCAD", "USDCHF", "NZDUSD"};
//+------------------------------------------------------------------+
//| Custom indicator initialization function                         |
//+------------------------------------------------------------------+
int OnInit()
  {
//--- indicator buffers mapping
   SetIndexBuffer(0,r_tBuffer,INDICATOR_DATA);
   SetIndexBuffer(1,r_tColors,INDICATOR_COLOR_INDEX);
   SetIndexBuffer(2,sigBuffer,INDICATOR_DATA);   
//---
   ArraySetAsSeries(r_tColors,true);
   ArraySetAsSeries(r_tBuffer,true);
   ArraySetAsSeries(sigBuffer,true);
//---      
   IndicatorSetInteger(INDICATOR_DIGITS,6);
   IndicatorSetInteger(INDICATOR_LEVELS, 2);
   IndicatorSetDouble(INDICATOR_LEVELVALUE,0,threshold);
   IndicatorSetDouble(INDICATOR_LEVELVALUE,1,threshold-exitBuffer);
   IndicatorSetString(INDICATOR_SHORTNAME,"kuramoto_rolling_raw"+IntegerToString(WindowSize_)+"_"+IntegerToString(NormalizePeriod_)+"_"+DoubleToString(threshold,2));
//---
      
   for(int s=0;s<ArraySize(tempPair);s++)
     {
      int count=0; string symbol_name="";     
      for(int i=0;i<SymbolsTotal(false);i++){         
         symbol_name=SymbolName(i,false);
         if(StringFind(symbol_name,tempPair[s],0)>=0)
           {
            count++;
            break;
           }
         }
      if(count>=1)
        {
         ArrayResize(pairs,ArraySize(pairs)+1,0);
         pairs[ArraySize(pairs)-1]=symbol_name;
        }
     }
     
    string ttle="Time";
    for(int i=0;i<ArraySize(pairs);i++)
       ttle+=","+pairs[i];  

   return(INIT_SUCCEEDED);
  }
//+------------------------------------------------------------------+
//| Custom indicator iteration function                              |
//+------------------------------------------------------------------+
int OnCalculate(const int32_t rates_total,
                const int32_t prev_calculated,
                const datetime &time[],
                const double &open[],
                const double &high[],
                const double &low[],
                const double &close[],
                const long &tick_volume[],
                const long &volume[],
                const int32_t &spread[])
  {
//---
    if(!isNewBar())return rates_total; 
    if(prev_calculated==0){
      ArrayInitialize(r_tBuffer,EMPTY_VALUE);
      ArrayInitialize(r_tColors,0);
      ArrayInitialize(sigBuffer,EMPTY_VALUE);      
    }
    
    int statBars=1500;
    int countedBars = prev_calculated==0? rates_total>statBars? rates_total-statBars : 0 : prev_calculated-2;
    
    int needed_rows = WindowSize_ + NumPoints_ + NormalizePeriod_; 
    countedBars  = MathMax(countedBars,needed_rows); // ensure we meet the required min size for first value calculatio     
        
    for(int lim=countedBars;lim<rates_total;lim++) //default series false
      {
       int k = iBarShift(_Symbol,_Period,time[lim]);  //get series true index to use with iTime, iclose etc       
       if(k==-1)return 0; //start calculations all over
      
       double raw_data[][8]; //feed series true ie 0 = newest price: series
       int row_count = 0;
       int endloop = k+needed_rows;
       for (int i=k; i < endloop; i++) {  
           datetime time = iTime(_Symbol,_Period,i);
           if(time==0)continue;
           string data = TimeToString(time, TIME_DATE|TIME_MINUTES);
           bool valid = true;
           double closesP[8];
           for(int j=0;j<ArraySize(pairs);j++)
             {
              int indx = iBarShift(pairs[j],_Period,time,true);              
                double close[];               
              double close_ = CopyClose(pairs[j],_Period,indx, 1, close)<1? 0: close[0];
              valid = indx==-1 || close_==0? false:true;if(!valid){if(endloop<2*(k+needed_rows)) endloop++; break;} //sometime there are mismatches in number of bars per symbol, we try sync all since this row was invalid we add 1 to compensate with some arbitrary limt just incse
              data+=indx==-1 || close_==0? ",NULL" : (","+DoubleToString(close_,(int) SymbolInfoInteger(pairs[j],SYMBOL_DIGITS)));   
              closesP[j]=close_;        
             }
           if(!valid)continue;
           int s=ArrayRange(raw_data,0);
           ArrayResize(raw_data,s+1);
           for(int aset=0;aset<8;aset++)
             raw_data[s][aset] = closesP[aset];
           row_count++;
       }     
      
      double closePrices[][8];
      ArrayResize(closePrices,row_count);
      for(int size=row_count-1,newsize=0; size>=0; size--){  //loop such that 0 in arr is oldest price: series false
         for(int asst=0;asst<8;asst++)
            closePrices[newsize][asst] = raw_data[size][asst];        //copy to flip aray
         newsize++;
      }
      r_tBuffer[k] = EMPTY_VALUE;
      r_tColors[k] = r_tColors[k+1];
      sigBuffer[k] = EMPTY_VALUE;
      
       if(row_count < needed_rows) {
           Print("Not enough rows: ", row_count, "vs",needed_rows," time",time[lim]);
           continue;
       }
        
      double r_t[]; //Note this is seeries false 0=oldest r(t)
      Mainexecution(WindowSize_,NormalizePeriod_,closePrices,r_t,NumPoints_);   
      //for(int i=0;i<ArraySize(r_t);i++)
      //  printf("r_t %i = %f",i,r_t[i]);
      if(k==0)continue;
      r_tBuffer[k] = r_t[0];
      r_tColors[k] = (r_tColors[k+1]==1 && r_tBuffer[k]>threshold - exitBuffer) || (r_tColors[k+1]==0 && r_tBuffer[k]>threshold)? 1 : 0;
      sigBuffer[k] =  r_tColors[k];
   }
   
   
//--- return value of prev_calculated for next call
   return(rates_total);
  }
//+------------------------------------------------------------------+

bool isNewBar()
{
   static datetime dt=0;
   if(dt>=iTime(_Symbol,_Period,0))return false;
   dt=iTime(_Symbol,_Period,0);
   return true;
}
 //--- Main execution ---
void Mainexecution(int WindowSize,int NormalizePeriod,double &close_matrix[][8],double &r_t[],double &dir,int NumPoints=1)
{
    int needed_rows = WindowSize + NumPoints + NormalizePeriod;
    int row_count = ArrayRange(close_matrix,0);

    if(row_count < needed_rows) {
        Print("Not enough rows: ", row_count);
        return;
    }
    
    // --- Compute log returns ---
    double log_returns[][8];
    ArrayResize(log_returns, row_count - 1);
//    for (int j = 0; j < 8; j++) {
//        double prices[];
//        ArrayResize(prices, row_count);
//        for (int i = 0; i < row_count; i++)
//            prices[i] = close_matrix[i][j];
//
//        double returns[];
//        GetLogReturns(prices, returns);
//        for (int i = 0; i < ArraySize(returns); i++)
//            log_returns[i][j] = returns[i];
//    }
    for (int j = 0; j < 8; j++) {
       double prices[];
       ArrayResize(prices, row_count);
       for (int i = 0; i < row_count; i++)
           prices[i] = close_matrix[i][j];
   
       double returns[];
       GetLogReturns(prices, returns);
   
       int sign = DirectionSign(pairs[j]); // Apply directional sign
       for (int i = 0; i < ArraySize(returns); i++)
           log_returns[i][j] = sign * returns[i];
      }
    // --- Normalize returns ---
    int norm_rows = row_count - 1 - NormalizePeriod;
    double normalized[][8];
    ArrayResize(normalized, norm_rows);
    for (int j = 0; j < 8; j++) {
        double series[];
        ArrayResize(series, row_count - 1);
        for (int i = 0; i < row_count - 1; i++)
            series[i] = log_returns[i][j];

        double norm[];
        NormalizeSeries(series, NormalizePeriod, norm);
        for (int i = 0; i < ArraySize(norm); i++)
            normalized[i][j] = norm[i];
    }
    // --- Transpose to [asset][time] ---
    double normalizedMatrix[][8]; // Declare as [time][asset]
    ArrayResize(normalizedMatrix, norm_rows);
   
    for (int i = 0; i < norm_rows; i++) {
        for (int j = 0; j < 8; j++)
           normalizedMatrix[i][j] = normalized[i][j];
    }
    // --- Compute Kuramoto ---
    ComputeKuramoto(normalizedMatrix, WindowSize, NumPoints,r_t,dir);
}



// --- Compute log returns ---
void GetLogReturns(double &prices[], double &logReturns[]) {
    int len = ArraySize(prices);
    ArrayResize(logReturns, len - 1);
    for (int i = 1; i < len; i++)
        logReturns[i - 1] = MathLog(prices[i] / prices[i - 1]);
}

// --- Normalize series ---
void NormalizeSeries(double &series[], int period, double &normalized[]) {
    int len = ArraySize(series);
    ArrayResize(normalized, len - period);
    for (int i = 0; i < len - period; i++) {
        double sum = 0, sumSq = 0;
        for (int j = 0; j < period; j++) {
            double val = series[i + j];
            sum += val;
            sumSq += val * val;
        }
        double mean = sum / period;
        double std = MathSqrt(sumSq / period - mean * mean);
        normalized[i] = (series[i + period - 1] - mean) / std;
    }
}

// --- Compute Kuramoto r(t) ---
void ComputeKuramoto(double &matrix_[][], int windowSize, int numPoints,double &r_t[],double &directionBias) {
    int numAssets = ArrayRange(matrix_, 1);//Print(numAssets," ",windowSize);
    numPoints = 1;
    for (int t=numPoints-1; t>=0; t--) {
        double phaseList[];
        ArrayResize(phaseList, numAssets);

        for (int asset = 0; asset < numAssets; asset++) {
            double window[];
            ArrayResize(window, windowSize); int s=ArrayRange(matrix_,0);
            for (int i = windowSize-1,j=s-1; i>=0; i--){        
                window[i] = matrix_[j - t][asset];
                j--;
            }
            //ArrayPrint(window);
            double theta = ComputeHilbertPhaseExact(window, windowSize);
            phaseList[asset] = theta;
        }          
        for (int ij = 0; ij < numAssets; ij++) {
            int sign = DirectionSign(pairs[ij]);
            directionBias += sign * MathCos(phaseList[ij]);
        }
        directionBias /= numAssets;    
         
        double sumReal = 0, sumImag = 0;
        for (int i = 0; i < numAssets; i++) {
            sumReal += MathCos(phaseList[i]);
            sumImag += MathSin(phaseList[i]);
        }

        double r_t_ = MathSqrt(sumReal * sumReal + sumImag * sumImag) / numAssets;
        int ss = ArraySize(r_t);
        ArrayResize(r_t,ss+1);
        r_t[ss] = r_t_;      
        //Print("r(t=", t, ") = ", DoubleToString(r_t_, 6));
    }
}


//+------------------------------------------------------------------+
//| Compute Hilbert phase of last sample using manual FFT/IFFT       |
//+------------------------------------------------------------------+
double ComputeHilbertPhaseExact(double &signal[], int len)
{
   if(len <= 0)
      return 0.0;

   int padded_len = NextPowerOfTwo(len);
   double padded_signal[];
   ArrayResize(padded_signal, padded_len);
   for(int i = 0; i < len; i++)
      padded_signal[i] = signal[i];
   for(int i = len; i < padded_len; i++)
      padded_signal[i] = 0.0;

   double re[], im[];
   ArrayResize(re, padded_len);
   ArrayResize(im, padded_len);
   for(int i = 0; i < padded_len; i++) {
      re[i] = padded_signal[i];
      im[i] = 0.0;
   }

   FFT(re, im, padded_len, false); // forward

   for(int i = 0; i < padded_len; i++) {
      if(i == 0) continue;
      else if(i < padded_len / 2) {
         re[i] *= 2.0;
         im[i] *= 2.0;
      }
      else if(i == padded_len / 2 && padded_len % 2 == 0) {
         // Nyquist, keep
      }
      else {
         re[i] = 0.0;
         im[i] = 0.0;
      }
   }

   FFT(re, im, padded_len, true); // inverse

   double r = re[len - 1];
   double i = im[len - 1];
   return MathArctan2(-i, r);
}
int NextPowerOfTwo(int x)
{
   int p = 1;
   while(p < x) p <<= 1;
   return p;
}


//+------------------------------------------------------------------+
//| In-place Cooley-Tukey radix-2 FFT                                |
//+------------------------------------------------------------------+
void FFT(double &re[], double &im[], int n, bool inverse)
{
   int j = 0;
   for(int i = 0; i < n; i++) {
      if(i < j) {
         double temp = re[i]; re[i] = re[j]; re[j] = temp;
         temp = im[i]; im[i] = im[j]; im[j] = temp;
      }
      int m = n >> 1;
      while(m >= 1 && j >= m) {
         j -= m; m >>= 1;
      }
      j += m;
   }

   for(int s = 1; s <= MathFloor(MathLog(n) / MathLog(2)); s++) {
      int m = 1 << s;
      double angle = 2.0 * M_PI / m * (inverse ? -1.0 : 1.0);
      double wm_re = MathCos(angle), wm_im = MathSin(angle);
      for(int k = 0; k < n; k += m) {
         double w_re = 1.0, w_im = 0.0;
         for(int j = 0; j < m / 2; j++) {
            int even = k + j;
            int odd = k + j + m / 2;
            double u_re = re[even], u_im = im[even];
            double t_re = re[odd] * w_re - im[odd] * w_im;
            double t_im = re[odd] * w_im + im[odd] * w_re;
            re[even] = u_re + t_re;
            im[even] = u_im + t_im;
            re[odd] = u_re - t_re;
            im[odd] = u_im - t_im;
            double tmp_w_re = w_re * wm_re - w_im * wm_im;
            w_im = w_re * wm_im + w_im * wm_re;
            w_re = tmp_w_re;
         }
      }
   }

   if(inverse) {
      for(int i = 0; i < n; i++) {
         re[i] /= n;
         im[i] /= n;
      }
   }
}

int DirectionSign(string symbol) {
   // Return +1 if USD is quote (e.g. EURUSD), -1 if USD is base (e.g. USDJPY)
   if(StringFind(symbol, "USD") == 0) // starts with USD
      return -1;
   return +1;
}
