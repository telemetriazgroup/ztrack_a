async def Procesar_Trama() :
    #pedir todo los dispositivos afiliados 
    data_general_collection = collection(bd_gene("dispositivos"))
    print("EyoooZ")
    #print(bd_gene("dispositivos"))
    notificacions=[]
    secuencia_notificacions = []

    async for notificacion in data_general_collection.find({"estado":1},{"_id":0}).sort({"created_at":-1}):
        notificacion_procesos = []

        if(notificacion['imei'] =="860389053949943" or notificacion['imei'] =="868428044554560") :
            print("procesando cerro prieto->")
            print(notificacion['imei'])



        notificacions.append(notificacion)
        proceso_collection = collection(bd_gene("proceso"))
        imei =  notificacion['imei'] if notificacion['imei'] else None
        #print("imei es:")
        #print(imei)

        #print("********")
        #print(notificacion['imei'])
        if imei :
            #print("oliii")
            base_collection = collection(bd_gene(notificacion['imei']))
            conforme =str(notificacion['imei'])+"OK"
            print("conforme")
            print(conforme)
            conforme_collection = collection(bd_gene(conforme))

            coincidencia_dato = await proceso_collection.find_one({"imei":notificacion['imei'] ,"estado":1},{"_id":0})
            #se entinede que no hay datos buscamos todo
            #print("jejeje")
            #print(coincidencia_dato)
            if coincidencia_dato :
                #sino existe etiqueta hasta , darlo como none , contralar error de campo hasta de key
                if 'hasta' not in coincidencia_dato:
                    coincidencia_dato['hasta'] = None
  
            

                fecha_ok =coincidencia_dato['hasta']
                #si fecha_ok es None,asumir fecha de hoy menos una hora para busqueda 
                if fecha_ok is None:
                    #hora esta en gmt-5
                    #"i": {"$in": ["120a", "130b"]}
                    busqueda_ok = {"i":notificacion['imei'] ,"estado":1}
                    #busqueda_ok = {"i": {"$in": ["860389053949943","868428044554560"] },"estado":1}

                else : 
                    busqueda_ok = {"i":notificacion['imei'] ,"estado":1, "fecha": {"$gt": fecha_ok}}
                    #busqueda_ok = {"i": {"$in": ["860389053949943","868428044554560"] },"estado":1, "fecha": {"$gt": fecha_ok}}


                #async for notificacion_proceso in base_collection.find({"i":notificacion['imei'] ,"estado":1, "fecha": {"$gt": coincidencia_dato["hasta"]}},{"_id":0}).sort({"fecha":-1}):
                #busqueda de cerro prieto 
                print("busqueda_ok")
                print(busqueda_ok)
                #cantidad de datos a procesar 
                cantidad_datos =await base_collection.count_documents(busqueda_ok)
                print("cantidad_datos")
                print(cantidad_datos)


                async for notificacion_proceso in base_collection.find(busqueda_ok,{"_id":0}).sort({"fecha":1}):
                    print("notificacion_proceso")
                    print(notificacion_proceso)
                    fecha_ok=notificacion_proceso['fecha']
                    notificacion_procesos.append(notificacion_proceso)
                    validado_json = proceso_general_termo_king(notificacion_proceso)
                    print("validado_json")
                    print(validado_json)
                    #return 0

                    #print("######333333")
                    print("coincidencia de dato")
                    print(coincidencia_dato)
                    if(notificacion_proceso['i'] =="860389053949943" or notificacion_proceso['i'] =="868428044554560") :
                        print("procesando cerro prieto XD")

                        cerro_prieto_ultimo_db = collection("cerro_prieto_ultimo")
                        #consultamos si existe datos en cerro_prieto_ultimo y de exitir nos quedamos con el campo fecha
                        cerro_prieto_ultimo_data = await cerro_prieto_ultimo_db.find_one({"imei": notificacion_proceso['i']},{"_id":0})
                        if cerro_prieto_ultimo_data :
                            fecha_ok = cerro_prieto_ultimo_data['fecha']
                        else :
                            fecha_ok = None

                        if notificacion_proceso['i'] =="868428044554560":
                            #vericar que exista campo rs , de no existir salir del proceso
                            ##primero 
                            notificacion_proceso['i'] ="860389053949943"
                            print("rs")
                            print(notificacion_proceso['rs'])
                            print("d02")
                            print(notificacion_proceso['d02'])
                            if not notificacion_proceso['rs'] :
                                continue
                            else :
                                #modificar rs para que incluya "STARCOOL_CONSULTA:"+ campo d02 +"&"+campo rs , sino hay campo d02 no modificar rs
                                if  notificacion_proceso['d02'] :
                                    notificacion_proceso['rs'] = "STARCOOL_CONSULTA:"+ notificacion_proceso['d02'] +"&"+ notificacion_proceso['rs']
                                    print("rs modificado")
                                    print(notificacion_proceso['rs'])
                        print("procesando cerro prieto")
                        print(validado_json)
                        trama_extra =  notificacion_proceso['rs'] if notificacion_proceso['rs'] else None
                        #trama_extra = notificacion_proceso['rs']
                        # procesar_cerro_prieto()
                        if trama_extra :
                            trama_cerro_prieto = procesar_cerro_prieto(trama_extra)
                            print("trama cerro prieto procesada")
                            print(trama_cerro_prieto)
                            #unir los dos json 
                            validado_json['imei'] = notificacion_proceso['i']
                            trama_cerro_prieto.update(validado_json)
                            print("json final cerro prieto")
                            print(trama_cerro_prieto)
                            #guardar trama_cerro_prieto en coleccion cerro_prieto
                            cerro_prieto_db = collection("cerro_prieto")
                            guardar_cerro_prieto = await cerro_prieto_db.insert_one(trama_cerro_prieto)
                            # insertar en coleccion cerro_prieto_ultimo el ultimo dato disponible de cerro prieto
                            
                            trama_cerro_prieto.pop("_id", None)  # <-- esta línea es clave

                            actualizar_cerro_prieto_ultimo = await cerro_prieto_ultimo_db.update_one(
                                {"imei": notificacion_proceso['i']},
                                {"$set": trama_cerro_prieto},
                                upsert=True
                            )
                            #
                            print("guardado en cerro prieto ok")
  

                    
                    ok_conforme = conforme_collection.insert_one(validado_json)

                    #actualizar a cada proceso a estado 2
                    estado_dos = base_collection.update_one({"fecha":notificacion_proceso['fecha']},{"$set":{"estado":2}})
                ok_proceso = proceso_collection.update_one({"imei":notificacion['imei']},{"$set":{"hasta":fecha_ok}})
            else :

                fecha_ok =None
                async for notificacion_proceso in base_collection.find({"i":notificacion['imei'] ,"estado":1},{"_id":0}).sort({"fecha":-1}):
                    print("no hay coincidencia de dato")
                    print(notificacion['imei'])
                    fecha_ok=notificacion_proceso['fecha']
                    notificacion_procesos.append(notificacion_proceso)
                    validado_json = proceso_general_termo_king(notificacion_proceso)

                    if(notificacion_proceso['i'] =="860389053949943" or notificacion_proceso['i'] =="868428044554560") :
                        print("procesando cerro prieto XD")

                        cerro_prieto_ultimo_db = collection("cerro_prieto_ultimo")
                        #consultamos si existe datos en cerro_prieto_ultimo y de exitir nos quedamos con el campo fecha
                        cerro_prieto_ultimo_data = await cerro_prieto_ultimo_db.find_one({"imei": notificacion_proceso['i']},{"_id":0})
                        if cerro_prieto_ultimo_data :
                            fecha_ok = cerro_prieto_ultimo_data['fecha']
                        else :
                            fecha_ok = None

                        if notificacion_proceso['i'] =="868428044554560":
                            #vericar que exista campo rs , de no existir salir del proceso
                            ##primero 
                            notificacion_proceso['i'] ="860389053949943"
                            print("rs")
                            print(notificacion_proceso['rs'])
                            print("d02")
                            print(notificacion_proceso['d02'])
                            if not notificacion_proceso['rs'] :
                                continue
                            else :
                                #modificar rs para que incluya "STARCOOL_CONSULTA:"+ campo d02 +"&"+campo rs , sino hay campo d02 no modificar rs
                                if not notificacion_proceso['d02'] :
                                    notificacion_proceso['rs'] = "STARCOOL_CONSULTA:"+ notificacion_proceso['d02'] +"&"+ notificacion_proceso['rs']
                                    print("rs modificado")
                                    print(notificacion_proceso['rs'])
                        print("procesando cerro prieto")
                        print(validado_json)
                        trama_extra =  notificacion_proceso['rs'] if notificacion_proceso['rs'] else None
                        #trama_extra = notificacion_proceso['rs']
                        # procesar_cerro_prieto()
                        if trama_extra :
                            trama_cerro_prieto = procesar_cerro_prieto(trama_extra)
                            print("trama cerro prieto procesada")
                            print(trama_cerro_prieto)
                            #unir los dos json 
                            trama_cerro_prieto.update(validado_json)
                            print("json final cerro prieto")
                            print(trama_cerro_prieto)
                            #guardar trama_cerro_prieto en coleccion cerro_prieto
                            cerro_prieto_db = collection("cerro_prieto")
                            guardar_cerro_prieto = await cerro_prieto_db.insert_one(trama_cerro_prieto)
                            # insertar en coleccion cerro_prieto_ultimo el ultimo dato disponible de cerro prieto
                            
                            trama_cerro_prieto.pop("_id", None)  # <-- esta línea es clave

                            actualizar_cerro_prieto_ultimo = await cerro_prieto_ultimo_db.update_one(
                                {"imei": notificacion_proceso['i']},
                                {"$set": trama_cerro_prieto},
                                upsert=True
                            )
                            #
                            print("guarado en cerro prieto ok")
  

                    ok_conforme = conforme_collection.insert_one(validado_json)
                    #actualizar a cada proceso a estado 2
                    estado_dos = base_collection.update_one({"fecha":notificacion_proceso['fecha']},{"$set":{"estado":2}})
                #procesar y actualizar proceso 
                proceso_json = {"imei":notificacion['imei'],"estado":1,"fecha_inicio":datetime.now(),"hasta":fecha_ok}
                ok_proceso = proceso_collection.insert_one(proceso_json)
        secuencia_notificacions.append(notificacion_procesos)
    res = {
        "general" : notificacions ,
        "secuencia" : secuencia_notificacions
    }
    return res
  
