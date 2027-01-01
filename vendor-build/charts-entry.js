// Only the ECharts modules the dashboard uses.
import * as echarts from 'echarts/core';
import {TreemapChart, BarChart} from 'echarts/charts';
import {TooltipComponent, GridComponent, AriaComponent, TitleComponent} from 'echarts/components';
import {CanvasRenderer} from 'echarts/renderers';
echarts.use([TreemapChart, BarChart, TooltipComponent, GridComponent, AriaComponent, TitleComponent, CanvasRenderer]);
export default echarts;
