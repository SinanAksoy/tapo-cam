#include <libavcodec/avcodec.h>
#include <libavformat/avformat.h>
#include <libavutil/time.h>
#include <libswscale/swscale.h>
#include <stdio.h>
#include <stdlib.h>
#ifdef _WIN32
#include <io.h>
#include <fcntl.h>
#endif
#include <string.h>
#define CHECK(expr) do { int rc=(expr); if(rc<0){fprintf(stderr,"line %d %d\n",__LINE__,rc);return 2;} } while(0)

static void emit(AVPacket *jpeg, int64_t stamp) {
    printf("%d %lld\n",jpeg->size,(long long)stamp);
    fwrite(jpeg->data,1,jpeg->size,stdout);
    fflush(stdout);
}

int main(int argc,char **argv){
#ifdef _WIN32
    // Prevent CRLF translation from corrupting JPEG bytes or frame headers.
    if (_setmode(_fileno(stdout), _O_BINARY) == -1) return 1;
#endif
    CHECK(avformat_network_init());
    char url[2048];
    if(argc!=2 || !fgets(url,sizeof url,stdin)) return 1;
    url[strcspn(url,"\n")]=0;
    int still=argv[1][0]=='8', fps=argv[1][0]=='1'?6:15;
    av_log_set_level(AV_LOG_QUIET);
    AVFormatContext *fmt=NULL;
    AVDictionary *opts=NULL;
    av_dict_set(&opts,"rtsp_transport","tcp",0);
    av_dict_set(&opts,"allowed_media_types","video",0);
    av_dict_set(&opts,"timeout","5000000",0);
    CHECK(avformat_open_input(&fmt,url,NULL,&opts));
    int fixture=strncmp(url,"rtsp://",7)!=0;
    if(fixture) CHECK(avformat_find_stream_info(fmt,NULL));
    int idx=av_find_best_stream(fmt,AVMEDIA_TYPE_VIDEO,-1,-1,NULL,0);
    CHECK(idx);
    AVStream *st=fmt->streams[idx];
    AVCodecContext *dec=avcodec_alloc_context3(avcodec_find_decoder(st->codecpar->codec_id));
    CHECK(avcodec_parameters_to_context(dec,st->codecpar));
    dec->thread_count=3;
    CHECK(avcodec_open2(dec,NULL,NULL));
    AVPacket *pkt=av_packet_alloc(),*out=av_packet_alloc();
    AVFrame *frame=av_frame_alloc(),*dst=av_frame_alloc();
    AVCodecContext *enc=NULL;
    struct SwsContext *scale=NULL;
    int64_t frame_number=0;
    int64_t next=AV_NOPTS_VALUE,begin=av_gettime_relative();
    while(av_read_frame(fmt,pkt)>=0){
        if(pkt->stream_index!=idx){av_packet_unref(pkt);continue;}
        int64_t origin=fmt->start_time_realtime;
        if(still){
            if(fixture || origin!=AV_NOPTS_VALUE || av_gettime_relative()-begin>5500000){
                int64_t stamp=origin==AV_NOPTS_VALUE || pkt->pts==AV_NOPTS_VALUE ? 0 :
                    origin+av_rescale_q(pkt->pts,st->time_base,AV_TIME_BASE_Q);
                emit(pkt,stamp);
                break;
            }
            av_packet_unref(pkt);
            continue;
        }
        int ret=avcodec_send_packet(dec,pkt);
        av_packet_unref(pkt);
        if(ret<0) continue;
        while(avcodec_receive_frame(dec,frame)==0){
            int64_t pts=frame->best_effort_timestamp;
            int64_t us=pts==AV_NOPTS_VALUE?AV_NOPTS_VALUE:av_rescale_q(pts,st->time_base,AV_TIME_BASE_Q);
            if(us!=AV_NOPTS_VALUE){
                if(next==AV_NOPTS_VALUE || llabs(us-next)>1000000) next=us;
                if(us<next) continue;
                next+=1000000/fps;
            }
            if(!enc){
                enc=avcodec_alloc_context3(avcodec_find_encoder(AV_CODEC_ID_MJPEG));
                dst->width=enc->width=frame->width;
                dst->height=enc->height=frame->height;
                dst->format=enc->pix_fmt=AV_PIX_FMT_YUVJ420P;
                enc->time_base=(AVRational){1,fps};
                enc->flags|=AV_CODEC_FLAG_QSCALE;
                dst->quality=enc->global_quality=5*FF_QP2LAMBDA;
                enc->thread_type=FF_THREAD_SLICE;
                enc->thread_count=3;
                CHECK(avcodec_open2(enc,NULL,NULL));
                CHECK(av_frame_get_buffer(dst,32));
            }
            CHECK(av_frame_make_writable(dst));
            // The classic scaler API also works with Debian's FFmpeg 5.
            scale=sws_getCachedContext(scale,frame->width,frame->height,frame->format,
                                       dst->width,dst->height,dst->format,
                                       SWS_BILINEAR,NULL,NULL,NULL);
            if(!scale) return 2;
            CHECK(sws_scale(scale,(const uint8_t *const *)frame->data,frame->linesize,
                            0,frame->height,dst->data,dst->linesize));
            dst->pts=frame_number++;
            CHECK(avcodec_send_frame(enc,dst));
            CHECK(avcodec_receive_packet(enc,out));
            emit(out,origin==AV_NOPTS_VALUE || us==AV_NOPTS_VALUE?0:origin+us);
            av_packet_unref(out);
        }
    }
    avformat_close_input(&fmt);
    avformat_network_deinit();
    return 0;
}
